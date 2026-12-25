# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (research R10) and AGENTS.md ("Write tests for new functionality") require them. Test tasks come before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered as an increment.

**PR split** (AGENTS.md: separate PRs for frontend and backend): backend tasks touch `pkg/`, `apps/`, `conf/` and `contribute/`; frontend tasks touch `public/app/` and E2E specs. Each phase lists both where it has both. Do not push without human approval.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6, from spec.md. Setup, Foundational and Polish tasks have no story label.
- Field constraints cite `data-model.md` as `Entity.field`. Each constrained field is cited by at least one implementing task.

## Path Conventions

- Backend domain: `pkg/services/ngalert/responseactions/` (new package, plan R1)
- Frontend feature: `public/app/features/alerting/unified/response-actions/`
- Spec documents: `specs/001-alert-response-actions/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration keys and reading the directory-scoped rules before any code change

- [ ] T001 Read `public/app/features/alerting/unified/AGENTS.md`, `contribute/backend/instrumentation.md`, `contribute/backend/style-guide.md` (integration tests section) and `public/app/features/alerting/unified/TESTING.md`; note any rule that changes a task below in `specs/001-alert-response-actions/research.md`
- [ ] T002 [P] Register the `alertingResponseActions` toggle in `pkg/services/featuremgmt/registry.go` (stage experimental, expression `"false"`, owner `grafanaAlertingSquad`), then run `make gen-feature-toggles` (FR-046, research R12)
- [ ] T003 [P] Add the operator settings `response_actions_run_retention` (default `30d`, FR-034) and `response_actions_executions_per_minute` (default `60`, FR-047) under `[unified_alerting]` in `conf/defaults.ini`, and load them in the existing alerting settings path used by `pkg/services/ngalert/ngalert.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Verify the open items from plan.md, then build the schema, model, stores, encryption, identity, permissions, metrics and frontend API slice that every story uses. No user story starts before this phase completes.

### Verify open items (decisions recorded in the named documents)

- [ ] T004 Verify open item 1: whether the App SDK in `apps/alerting/notifications` (kinds in `kinds/`, `make gen-apps`) can model the action library with create, update, delete, list, test and runs subresources; record the decision and the accepted-exception status in `specs/001-alert-response-actions/research.md` R7
- [ ] T005 [P] Verify open item 2: that `StartsAt` is identical across replicas for one firing episode, by reading `pkg/services/ngalert/state/` and the state persistence path (`alertingSaveStatePeriodic`); record the result in research.md R2
- [ ] T006 [P] Verify open item 3: the public route group in `pkg/api/api.go` that bypasses session auth for no-login POSTs, and how CSRF and `X-Grafana-Org-Id` apply there; record the result in research.md R5
- [ ] T007 [P] Verify open item 4: which package in `github.com/grafana/alerting` (version pinned in `go.mod`) builds Slack, Teams, email and webhook payloads, and whether it accepts `responseLinks` and link buttons; record the result and the cross-repo change needed in research.md Findings and `contracts/notification-payload.md`
- [ ] T008 [P] Verify open item 5: whether the alert instance timeline is the annotation-based state history in `pkg/services/ngalert/state/historian/`; record the result in `specs/001-alert-response-actions/data-model.md` (Acknowledgement section)
- [ ] T009 [P] Verify open item 6: the outbound HTTP transport settings (proxy, TLS, timeouts) the webhook integration uses, and whether `grafana/alerting` exposes them or `pkg/infra/httpclient` must be used; record the result in research.md R3
- [ ] T010 [P] Verify open item 7: the usage-stats collector file under `pkg/services/ngalert/` for FR-045; record the file in research.md R11

### Schema, model and stores

- [ ] T011 Create migration `pkg/services/sqlstore/migrations/ualert/response_actions.go` with the four tables `ngalert_response_action`, `ngalert_rule_response_action`, `ngalert_response_action_run` and `ngalert_response_action_approval`, with every column and index in `specs/001-alert-response-actions/data-model.md` (the link token is not persisted). Add the per-org response-buttons flag column described in T059 to the admin configuration table in the same migration. Note: the plan says "five tables"; data-model.md defines four, and this task follows data-model.md
- [ ] T012 Register the migration in `pkg/services/sqlstore/migrations/ualert/ualert.go` and add table constants to `pkg/services/sqlstore/migrations/ualert/tables.go` if the existing files use them for `ngalert_*` tables
- [ ] T013 Define domain types in `pkg/services/ngalert/responseactions/model.go`: `Action`, `ActionInput`, `Attachment`, `Run`, `Approval`, and the enums for action type (`http`, `grafana`), mode (`automatic`, `manual`), trigger (`automatic`, `manual`, `link`, `test`), run state (`pending_approval`, `running`, `succeeded`, `failed`, `rejected`, `expired`), failure reason, approval decision (`approve`, `reject`), approval source (`grafana`, `slack`, `teams`) and actor source. Constants must match `data-model.md` `ResponseAction.type`, `RuleResponseAction.mode`, `ResponseActionRun.trigger`, `ResponseActionRun.state`, `ResponseActionRun.failure_reason`, `ResponseActionRunApproval.decision` and `ResponseActionRunApproval.source`
- [ ] T014 Implement action and attachment persistence in `pkg/services/ngalert/responseactions/store.go` with sqlstore parameterised queries: create, get, list, update with optimistic `version` check (`data-model.md` `ResponseAction.version`), delete, unique `name` per org (`ResponseAction.name`), and attachment CRUD keyed by `(org_id, rule_uid)` (`RuleResponseAction.rule_uid`, `RuleResponseAction.action_uid`)
- [ ] T015 Implement run and approval persistence in `pkg/services/ngalert/responseactions/store.go` (same file as T014, so run after it): insert run with `dedupe_key` (`ResponseActionRun.dedupe_key`, ignore unique-violation), conditional transition `UPDATE ... WHERE state = 'pending_approval'` (`ResponseActionRun.state`), finish-run update, list and get queries, and approval insert with unique `(run_uid, approver_key)` (`ResponseActionRunApproval.approver_key`, `ResponseActionRunApproval.decision`, `ResponseActionRunApproval.source`)
- [ ] T016 Create `pkg/services/ngalert/responseactions/store_integration_test.go` with `TestIntegrationResponseActionStore`: name uniqueness per org, stale-version rejection, NULL `dedupe_key` values not colliding for manual and test runs, dedupe unique index rejecting a second automatic insert, and duplicate approval rejection. Run it against SQLite here; MySQL and Postgres run in T119

### Secrets, identity and permissions

- [ ] T017 Implement secure-value handling in `pkg/services/ngalert/responseactions/secrets.go`, following the encryption pattern in `pkg/services/ngalert/notifier/crypto.go` with `pkg/services/secrets`: encrypt secure header values into `ResponseAction.secure_settings` on write, decrypt only for execution, and produce the `<secure>` placeholder for run records and reads (FR-004, FR-031, research R4)
- [ ] T018 [P] Create `pkg/services/ngalert/responseactions/secrets_test.go`: secure values round-trip through encryption, the ciphertext contains no plaintext, reads and run-record masking produce `<secure>`, and a non-secure header is never masked
- [ ] T019 Implement the org service identity in `pkg/services/ngalert/responseactions/identity.go`: idempotent creation of the **Alerting actions** service account with the Admin role on first use per org, guarded by the unique `(org_id, name)` constraint, using `pkg/services/serviceaccounts` (FR-039, research R9)
- [ ] T020 [P] Add an `identity_integration_test.go` in `pkg/services/ngalert/responseactions/` with `TestIntegrationAlertingActionsIdentity`: two concurrent first-use calls create exactly one service account per org
- [ ] T021 [P] Define the response-action permission scopes and the fixed roles `reader`, `writer` and `approver` (approve grantable to users and teams) in `pkg/services/accesscontrol/roles.go` and `pkg/services/accesscontrol/fixedrolesloader.go` (FR-037, research R9)

### Service skeleton, metrics and frontend API slice

- [ ] T022 Implement action CRUD orchestration in `pkg/services/ngalert/responseactions/service.go`: validate `name` (required, unique per org, `ResponseAction.name`), `type` (`ResponseAction.type`), and `version` on update (`ResponseAction.version`); the timeout, quorum, input and delete-guard rules are added in US5. Map errors to the status codes in `contracts/rest-api.md`
- [ ] T023 Register the metrics `grafana_alerting_response_action_*` and `grafana_alerting_response_link_uses_total` once in `pkg/services/ngalert/metrics/`, with bounded labels only (action type, trigger, state, operation, outcome, decision), following `contribute/backend/instrumentation.md` (FR-043, research R11)
- [ ] T024 [P] Create the frontend RTK Query slice `public/app/features/alerting/unified/api/responseActionsApi.ts` with typed endpoints for every route in `contracts/rest-api.md`, injected into `public/app/features/alerting/unified/api/alertingApi.ts`. If T004 decides the App SDK generates the client, replace this slice with the generated client instead and record the change
- [ ] T025 [P] Read the `grafanaAlertingSquad` toggle in `public/app/features/alerting/unified/featureToggles.ts` through a helper, for example `isResponseActionsEnabled()`, and expose it to the rule editor, navigation and Runs tab (FR-046)

**Checkpoint**: Schema, model, stores, encryption, identity, permissions, metrics and the frontend API slice are in place. User story work can start.

---

## Phase 3: User Story 1 - Run a fix automatically when an alert starts firing (Priority: P1) 🎯 MVP

**Goal**: An HTTP action attached in Automatic mode runs once per firing episode per instance, with retries on network and 5xx errors, a run record, and a Test path from the action.

**Independent Test**: Create an HTTP action with `{{ .Labels.host }}` in the URL, test it, attach it in Automatic mode, fire the rule for one instance over several evaluation cycles, and verify the target gets exactly one request, the run record shows request and response, and the run appears on the timeline.

### Tests for User Story 1

- [ ] T026 [P] [US1] Create `pkg/services/ngalert/responseactions/executor_test.go` with `testing/synctest` cases: redirects followed and the final URL recorded (`ResponseActionRun.request_url`), timeout from the action settings with default 10 s and maximum 60 s (`ResponseAction.settings`), response body captured to 4 KiB (`ResponseActionRun.response_body`), accepted status codes default to 2xx, and secure headers masked in `ResponseActionRun.request_headers`
- [ ] T027 [P] [US1] Create `pkg/services/ngalert/responseactions/dispatcher_retry_test.go` with `testing/synctest`: automatic runs retry only on network errors and 5xx, twice with backoff of about 1 s then 4 s with jitter; `ResponseActionRun.attempts` stays within 1 to 3; a 400 response is not retried
- [ ] T028 [P] [US1] Create `pkg/services/ngalert/responseactions/dispatcher_test.go`: Normal→Alerting creates one run; repeated evaluation while firing creates none; a re-fire after resolve creates a run for the new episode (`ResponseActionRun.episode_start`); with `RuleResponseAction.run_on_resolve` set, Alerting→Normal creates a run; with it unset, no run
- [ ] T029 [P] [US1] Create `pkg/services/ngalert/responseactions/dispatcher_integration_test.go` with `TestIntegrationDispatcherMultiReplica`: three dispatchers sharing one database receive the same transition and exactly one run is created (`ResponseActionRun.dedupe_key`, FR-036, SC-001)
- [ ] T030 [P] [US1] Create `pkg/services/ngalert/responseactions/ratelimit_test.go` with `testing/synctest`: executions past the per-org cap (`response_actions_executions_per_minute`) are recorded as `failed` with `ResponseActionRun.failure_reason` = `rate_limited`, never dropped; the window counts runs across replicas
- [ ] T031 [P] [US1] Create `pkg/services/ngalert/store/rules/response_actions_integration_test.go` with `TestIntegrationRuleAttachments`: omitting `responseActions` keeps existing attachments, an empty list removes them, and attachments on a data-source-managed rule are refused (FR-041, FR-042, `RuleResponseAction.rule_uid`)
- [ ] T032 [P] [US1] Create `public/app/features/alerting/unified/rule-editor/ResponseActionsStep.test.tsx` (Jest, RTL, MSW): picking an action, filling inputs, choosing Automatic or Manual, and the run-on-resolve toggle that defaults to off (`RuleResponseAction.run_on_resolve`)

### Implementation for User Story 1

- [ ] T033 [US1] Implement the HTTP executor in `pkg/services/ngalert/responseactions/executor.go`: method, final URL after redirects, headers, body, accepted status codes and timeout, using the transport chosen in T009; write `request_method`, `request_url`, `request_headers` (secure values masked via T017), `response_status`, `response_headers`, `response_body` (4 KiB), `duration` and `error_message` (`ResponseActionRun.request_url`, `ResponseActionRun.response_body`, `ResponseAction.settings`)
- [ ] T034 [US1] Implement template rendering for action URL, header values and body in `pkg/services/ngalert/responseactions/template.go`, with access to labels, annotations, values, rule UID, rule title, attachment inputs and the external URL (FR-003). An empty label renders as an empty string, with no fallback to another label (spec edge case)
- [ ] T035 [US1] Implement the dispatcher in `pkg/services/ngalert/responseactions/dispatcher.go`: accept transitions; compute `dedupe_key` as `org_id | rule_uid | fingerprint | episode_start | attachment_uid` (research R2); insert the run (`ResponseActionRun.dedupe_key`, `ResponseActionRun.episode_start`, `ResponseActionRun.attachment_uid`, `ResponseActionRun.action_name` snapshot, `ResponseActionRun.requested_by` = `automatic`); execute asynchronously; emit one server log line per run with org, rule, action, run, trigger, state and duration (FR-044) and the metrics from T023
- [ ] T036 [US1] Add the retry policy to `pkg/services/ngalert/responseactions/dispatcher.go`: automatic runs retry twice with backoff on network errors and 5xx only; other failures are final; record `ResponseActionRun.attempts` (1 to 3) and the final state (FR-013, research R3)
- [ ] T037 [US1] Implement the restart recovery sweep in `pkg/services/ngalert/responseactions/dispatcher.go`: on startup, runs left in `running` become `failed` with `ResponseActionRun.failure_reason` = `interrupted`; automatic runs are not re-executed (research R3)
- [ ] T038 [US1] Implement the per-org rate cap in `pkg/services/ngalert/responseactions/ratelimit.go`: count executed runs in the last 60 s from `ngalert_response_action_run` (index `(org_id, created)`), and record the run as `failed` with `rate_limited` when the cap in `response_actions_executions_per_minute` is reached (FR-047, research R12)
- [ ] T039 [US1] Wire the schedule loop in `pkg/services/ngalert/schedule/schedule.go` to pass Normal→Alerting transitions, and Alerting→Normal transitions where `RuleResponseAction.run_on_resolve` is set, to the dispatcher after state processing, without blocking evaluation (FR-010)
- [ ] T040 [US1] Construct the response-action services, dispatcher, rate cap and recovery sweep in `pkg/services/ngalert/ngalert.go` and the schedule options; run `make gen-go` if the Wire constructors change
- [ ] T041 [US1] Implement `Test` in `pkg/services/ngalert/responseactions/service.go`: run the action through the same executor against a sample or real instance with trigger `test` and `attachment_uid` null; return the run with response status, headers and body (FR-006, US1.5)
- [ ] T042 [US1] Create `pkg/services/ngalert/api/api_response_actions.go` with the thin handler for `POST /api/alerting/response-actions/{uid}/test` and register the route group under the toggle in `pkg/services/ngalert/api/api.go` (`contracts/rest-api.md`)
- [ ] T043 [US1] Implement rule attachment read and write in the ruler rule create, update and read conversion under `pkg/services/ngalert/api/`: optional `responseActions` array with `uid`, `actionUid`, `mode`, `runOnResolve` and `inputs`, refused for data-source-managed rules (FR-041, FR-042, `contracts/rest-api.md`)
- [ ] T044 [US1] Implement attachment persistence alongside rule writes in `pkg/services/ngalert/store/rules/`: preserve on omitted field, replace on array, validate `mode` (`data-model.md` `RuleResponseAction.mode`), and require every input with `ActionInput.required` and no `ActionInput.default` to have a value
- [ ] T045 [US1] Mirror the `responseActions` field in the Grafana rule resource conversion in `apps/alerting/rules/pkg/apis/` (conversion.go), gated by the toggle, using the same field names (FR-041, research R8)
- [ ] T046 [US1] Create `public/app/features/alerting/unified/response-actions/` and add `public/app/features/alerting/unified/rule-editor/ResponseActionsStep.tsx`: pick an action from the library, fill inputs, choose Automatic or Manual, toggle run-on-resolve (default off, `RuleResponseAction.run_on_resolve`), and show it only when the toggle is on (FR-008)
- [ ] T047 [US1] Change `public/app/features/alerting/unified/rule-editor/formDefaults.ts` and `formProcessing.ts` so attachments are loaded, sent and preserved on rule update when unchanged (FR-041)

**Checkpoint**: US1 works end to end. Automatic runs fire once per episode across replicas, retries and the rate cap apply, and runs are recorded. This is the MVP.

---

## Phase 4: User Story 2 - Acknowledge or silence an alert from chat without a Grafana login (Priority: P1)

**Goal**: Slack, Teams and email messages carry Acknowledge and Silence buttons. Opening a signed link shows a confirmation page without changing state. Confirm creates the silence or acknowledgement with no Grafana login.

**Independent Test**: Send a notification for a rule with response actions to a test webhook receiver, open **Silence 4h** in a browser not logged in to Grafana, confirm, and verify the silence exists with the instance labels as matchers for 4 hours.

### Tests for User Story 2

- [ ] T048 [P] [US2] Create `pkg/services/ngalert/responseactions/links_test.go`: token sign and verify with the HKDF subkey (label `alerting.response-links.v1`); any altered payload byte is refused; `Response link token.dur` defaults to `1h`; `Response link token.scope` defaults to `instance` and accepts only `instance`, `rule`, `labels`; `Response link token.matchers` is required for `labels`; `Response link token.op` accepts only `acknowledge`, `silence`, `run`, `approve`; verification uses constant-time comparison
- [ ] T049 [P] [US2] Create `pkg/services/ngalert/responseactions/links_handler_test.go`: GET renders the confirmation page and changes no state (FR-023); POST performs the operation once; a repeated POST shows "already done" with no duplicate silence; altered signature gives 403 with no change; a deleted rule gives 410; response buttons off gives 403; labels and display names are HTML-escaped (XSS); `acknowledge` and `silence` need no session, while `run` and `approve` redirect to login when anonymous
- [ ] T050 [P] [US2] Create `pkg/services/ngalert/responseactions/silence_integration_test.go` with `TestIntegrationSilenceFromLink`: a `scope=instance` link creates a silence whose matchers equal the instance labels with a 4 h duration, under the **Alerting actions** identity, and the timeline entry carries the responder's chat display name (FR-027, FR-028, FR-040)
- [ ] T051 [P] [US2] Create notifier tests in `pkg/services/ngalert/notifier/response_links_test.go`: Slack, Teams and email include Acknowledge, Silence 1h, Silence 4h and Silence 24h only for rules with response actions; a channel without link buttons gets text links; buttons are omitted when the org has response buttons off
- [ ] T052 [P] [US2] Create `public/app/features/alerting/unified/response-actions/ResponseActionsSettings.test.tsx` (Jest, RTL, MSW) for the org toggle that turns response buttons on or off (FR-030)

### Implementation for User Story 2

- [ ] T053 [US2] Implement signed links in `pkg/services/ngalert/responseactions/links.go`: payload with fields `v`, `org`, `rule`, `fp`, `op`, `dur`, `scope`, `matchers`, `comment`, `iat` (`data-model.md` Response link token); `base64url(payload).base64url(HMAC-SHA256)` with the HKDF subkey from `pkg/services/signingkeys`; constant-time verify; org check against the request; `dur` default `1h` and `scope` default `instance` (FR-024, FR-025, FR-027, research R5)
- [ ] T054 [US2] Implement the confirmation and outcome pages in `pkg/services/ngalert/responseactions/links_handler.go` using `html/template`: GET renders without state change; POST checks a form token bound to the link and the per-token POST rate limit, then performs the operation; outcomes Done, Already done, signature invalid (403), rule deleted (410), responses off (403), not alerting (409) and expired (410) per `contracts/response-links.md`; increment the link metric from T023
- [ ] T055 [US2] Register the public route group in `pkg/api/api.go` for `GET` and `POST /alerting/respond/{token}` without session auth for `acknowledge` and `silence`, with login required for `run` and `approve` (open item 3 from T006, FR-022, research R5)
- [ ] T056 [US2] Implement the Create silence operation in `pkg/services/ngalert/responseactions/grafana_ops.go` through the Alertmanager silence service in `pkg/services/ngalert/notifier/alertmanager.go`, running as the **Alerting actions** identity; scope `instance` (labels equal to the instance), `rule` (the rule identifier label) or `labels` (explicit matchers); duration from `Response link token.dur` (FR-027, FR-040)
- [ ] T057 [US2] Implement acknowledgement recording in `pkg/services/ngalert/responseactions/service.go` and the timeline write (historian or annotation kind per T008): `actor` as the Grafana identity or the chat display name, `actor_source` (`grafana`, `slack`, `teams`, `email`), `operation` `acknowledge` or `silence` (FR-028, `data-model.md` `Acknowledgement.actor_source`, `Acknowledgement.operation`)
- [ ] T058 [US2] Implement the refusal checks in `pkg/services/ngalert/responseactions/service.go`: rule deleted (410), response buttons off for the org (403, no runs or silences created), and instance not alerting for run requests (409) (`contracts/response-links.md`, FR-030)
- [ ] T059 [US2] Add the per-org response-buttons flag to the admin configuration path in `pkg/services/ngalert/store/admin_configuration.go` (column from T011, default on), and create the org settings endpoints `GET` and `PUT /api/alerting/response-actions/settings` in `pkg/services/ngalert/api/api_response_actions.go`, admin only (FR-030, `contracts/rest-api.md`)
- [ ] T060 [US2] Build the response link set for a notification in `pkg/services/ngalert/notifier/` and add Acknowledge, Silence 1h, Silence 4h and Silence 24h buttons to Slack, Teams and email payloads, with text-link fallback (FR-020, `contracts/notification-payload.md` section 1); implement the cross-repo part identified in T007 in `grafana/alerting` if needed
- [ ] T061 [US2] Add the `responseLinks` object with keys `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` to the webhook contact-point payload in `pkg/services/ngalert/notifier/`, present only for rules with response actions (FR-021, `contracts/notification-payload.md` section 2)
- [ ] T062 [P] [US2] Create `public/app/features/alerting/unified/response-actions/ResponseActionsSettings.tsx` with the org toggle for response buttons, using the endpoints from T024 (FR-030)
- [ ] T063 [US2] Add a Playwright E2E spec for the chat-only path in the repo's alerting E2E location (`e2e/` or `public/e2e/`, whichever holds alerting specs): open a confirmation link in a logged-out browser, see no silence yet, confirm, and see the silence (SC-002)

**Checkpoint**: US2 works without a Grafana login. Links are signed, pages change nothing until Confirm, and the silence and acknowledgement are recorded.

---

## Phase 5: User Story 3 - Run a risky action only after a second person approves it (Priority: P2)

**Goal**: Manual runs and automatic runs of approval-required actions wait in *Pending approval*. Quorum 1 to 3 with distinct approvers executes the run once. Requesters cannot approve their own manual runs. Pending runs expire after 2 hours.

**Independent Test**: Configure an action with quorum 2, request a manual run, approve as user A (still pending), approve as user B (executes once), and verify that the requester's own approval is refused.

### Tests for User Story 3

- [ ] T064 [P] [US3] Create `pkg/services/ngalert/responseactions/approvals_test.go`: quorum 2 needs two distinct approvers (`ResponseAction.approval_quorum`); the requester cannot approve a manual run (FR-015); an automatic run accepts any approver with the permission; a repeated approval returns "Already approved by you" with no error and no second count (FR-018); reject ends the run as `rejected` and never calls the target (FR-019); approval after `ResponseActionRun.expires_at` is refused
- [ ] T065 [P] [US3] Create `pkg/services/ngalert/responseactions/approvals_expiry_test.go` with `testing/synctest`: a pending run is marked `expired` 2 h after `ResponseActionRun.expires_at` was set and the target is never called (FR-017)
- [ ] T066 [P] [US3] Create `pkg/services/ngalert/responseactions/approvals_integration_test.go` with `TestIntegrationQuorumConcurrency`: two concurrent approvals that reach quorum produce exactly one transition from `pending_approval` to `running` (`ResponseActionRun.state`, research R6)
- [ ] T067 [P] [US3] Extend `pkg/services/ngalert/responseactions/links_handler_test.go` for `run` and `approve` links: GET never changes state; anonymous requests redirect to login; a run request for an instance that is not alerting gives 409
- [ ] T068 [P] [US3] Create `public/app/features/alerting/unified/response-actions/RunActionMenu.test.tsx` and `ApprovalControls.test.tsx` (Jest, RTL, MSW): the menu lists only manual attachments; a repeated approval shows "Already approved by you"; the requester sees no approve control

### Implementation for User Story 3

- [ ] T069 [US3] Implement approval logic in `pkg/services/ngalert/responseactions/approvals.go`: approver permission check (FR-015), requester rule for manual runs, distinct-approver counting on `(run_uid, approver_key)`, quorum from `ResponseActionRun.quorum`, conditional start to `running`, reject path, and `ResponseActionRunApproval.source` set to `grafana` (FR-016, FR-018, FR-019, research R6)
- [ ] T070 [US3] Implement the expiry sweep in `pkg/services/ngalert/responseactions/approvals.go` (also checked on every approve call): pending runs past `ResponseActionRun.expires_at` (`created + 2h`) become `expired` and are never executed (FR-017)
- [ ] T071 [US3] Register the expiry sweep in `pkg/services/ngalert/ngalert.go`
- [ ] T072 [US3] Implement the manual run request in `pkg/services/ngalert/responseactions/service.go`: refuse with 409 unless the instance is in the alerting state (FR-012); create the run with `ResponseActionRun.trigger` = `manual`, `ResponseActionRun.requested_by` = the user UID, `ResponseActionRun.quorum` copied from the action, and `ResponseActionRun.expires_at` when pending (FR-011)
- [ ] T073 [US3] Make the dispatcher in `pkg/services/ngalert/responseactions/dispatcher.go` create automatic runs of approval-required actions in `pending_approval` without calling the target (FR-014); `requested_by` = `automatic`
- [ ] T074 [US3] Add the manual run and approval endpoints to `pkg/services/ngalert/api/api_response_actions.go` and the route group: `POST /rules/{ruleUid}/instances/{fingerprint}/runs` (Run and Rule-Run permission) and `POST /runs/{runUid}/approvals` (Approve permission; repeated approval returns `200` with `alreadyApproved: true`), per `contracts/rest-api.md`
- [ ] T075 [US3] Add `run` and `approve` handling to `pkg/services/ngalert/responseactions/links_handler.go`: after Grafana login, `run` creates a manual run (approval may be required) and `approve` records an approval for a pending run; the result page shows the target's response when the quorum executes the run (FR-016, `contracts/response-links.md`)
- [ ] T076 [US3] Send approval requests to the approvers of a pending run through the rule's notification route, carrying the Approve link described in `contracts/response-links.md`. This is a decision: the spec says two different approvers are notified but gives no channel, so the rule's existing route is used. Record it in research.md R6
- [ ] T077 [US3] Add the manual run buttons to Slack, Teams and email payloads in `pkg/services/ngalert/notifier/`: one **Run: <action name>** per manual attachment, action name escaped for the target format (FR-020, `contracts/notification-payload.md` section 1)
- [ ] T078 [US3] Add `run_<action>` keys to the webhook `responseLinks` object in `pkg/services/ngalert/notifier/`, with URL-safe slugs unique per rule and numeric suffixes for duplicates (FR-021, `contracts/notification-payload.md` section 2)
- [ ] T079 [P] [US3] Create `public/app/features/alerting/unified/response-actions/RunActionMenu.tsx` for the instance **Run action** menu in the alert list and instance view, showing only manual attachments and hidden when the instance is not alerting (FR-011, FR-012)
- [ ] T080 [P] [US3] Create `public/app/features/alerting/unified/response-actions/ApprovalControls.tsx` with Approve and Reject controls, the "Already approved by you" message and the requester rule shown as a disabled control (FR-015, FR-018)

**Checkpoint**: US3 works. Quorum is enforced, the target runs once, and self-approval and expiry are refused.

---

## Phase 6: User Story 4 - Follow an incident from the run history (Priority: P2)

**Goal**: Anyone who can read a rule sees its runs on the rule's Runs tab, the cross-rule Runs page, and the instance timeline. Each run shows the request as sent, the response, approvals, and a Copy as curl command. Secure values stay masked and expired runs stay hidden.

**Independent Test**: Produce runs of each trigger type, sign in as a Viewer with read access to the rule's folder, and verify all runs are visible, secure header values are masked, and the curl command matches the request as sent.

### Tests for User Story 4

- [ ] T081 [P] [US4] Create `pkg/services/ngalert/api/api_response_actions_runs_test.go`: list filters (`ruleUid`, `actionUid`, `trigger`, `state`, `from`, `to`, `fingerprint`, `limit`, `cursor`); a Viewer with folder read sees runs, while a user without it gets 403 or 404; detail shows `<secure>` for secure headers (SC-006); runs past retention are omitted (SC-008)
- [ ] T082 [P] [US4] Create `pkg/services/ngalert/responseactions/curl_test.go`: the curl output reproduces method, final URL, headers (secure values as `<secure>`) and body as stored in the run record (FR-033, SC-005)
- [ ] T083 [P] [US4] Create `pkg/services/ngalert/responseactions/retention_test.go` with `testing/synctest`: the retention job deletes runs and approvals older than `response_actions_run_retention` (default 30 d); the API omits them before the job has run (FR-034, SC-008)
- [ ] T084 [P] [US4] Create `public/app/features/alerting/unified/response-actions/RunsPage.test.tsx`, `RuleRunsTab.test.tsx` and `RunDetail.test.tsx` (Jest, RTL, MSW): masking shown as `<secure>`, request and response side by side for a 400 response, Copy as curl, and the timeline merge of runs for one instance

### Implementation for User Story 4

- [ ] T085 [US4] Implement read methods in `pkg/services/ngalert/responseactions/service.go`: list runs with filters and cursor, get one run with approvals, rule runs, the retention cutoff applied in every read (FR-031, FR-032, FR-035), and folder-level read checks per run's rule (FR-038)
- [ ] T086 [US4] Implement the curl builder in `pkg/services/ngalert/responseactions/curl.go` from the stored request fields, with `<secure>` in place of secure values (FR-033, research R4)
- [ ] T087 [US4] Implement the retention job in `pkg/services/ngalert/responseactions/retention.go` deleting `ngalert_response_action_run` rows and their approvals older than `response_actions_run_retention` (`ResponseActionRun.created`), and register it in `pkg/services/ngalert/ngalert.go` (FR-034)
- [ ] T088 [US4] Add the `/runs`, `/runs/{runUid}`, `/runs/{runUid}/curl` and `/rules/{ruleUid}/runs` endpoints to `pkg/services/ngalert/api/api_response_actions.go`, following `contracts/rest-api.md`, and add the `fingerprint` filter that the instance timeline needs; update the `/runs` filters in `specs/001-alert-response-actions/contracts/rest-api.md`
- [ ] T089 [US4] Create `public/app/features/alerting/unified/response-actions/RunsPage.tsx` for the cross-rule list (**Response actions → Runs**), toggle-gated in `public/app/features/alerting/unified/navigation/` (FR-032)
- [ ] T090 [US4] Create `public/app/features/alerting/unified/response-actions/RunDetail.tsx`: request as sent, response with status, headers and body, approvals, duration and error, a **Copy as curl** control with help text that explains `<secure>` (FR-031, FR-033, research R4)
- [ ] T091 [US4] Create `public/app/features/alerting/unified/response-actions/RuleRunsTab.tsx` and add the **Runs** tab to the rule viewer under `public/app/features/alerting/unified/` (FR-032, research R8 for the rule-list change), toggle-gated
- [ ] T092 [US4] Merge runs for one instance into the instance timeline view under `public/app/features/alerting/unified/` using the `fingerprint` filter from T088 (FR-032)
- [ ] T093 [US4] Add a Playwright E2E spec in the repo's alerting E2E location for the Viewer read-only path: a Viewer with folder read sees the Runs tab and run details, does not see create, edit, test or approve controls, and sees secure values masked (SC-007)

**Checkpoint**: US4 works. Viewers can audit runs, secure values are masked, and curl matches the stored request.

---

## Phase 7: User Story 5 - Build and manage the org's action library (Priority: P3)

**Goal**: Editors and Admins create, edit, test and delete actions. HTTP actions have a validated timeout and encrypted secure headers. Grafana operations cover annotation, pause rule and Grafana API request. Viewers can read the library but never secure values.

**Independent Test**: As an Editor, create an HTTP action with a secure header and a Grafana action, then edit and delete them. As a Viewer, confirm the secure header is reported as secure and its value is never returned.

### Tests for User Story 5

- [ ] T094 [P] [US5] Create `pkg/services/ngalert/api/api_response_actions_library_test.go`: timeout above 60 gives 400 (`ResponseAction.settings`); unknown type gives 400 (`ResponseAction.type`); duplicate name gives 409 (`ResponseAction.name`); stale version gives 412 (`ResponseAction.version`); no read returns a secure value, including for Admins (`ResponseAction.secure_settings`, SC-006); Viewers get 403 on create, edit, test and delete
- [ ] T095 [P] [US5] Create `pkg/services/ngalert/responseactions/service_validation_test.go`: quorum outside 1 to 3 when approval is required is refused (`ResponseAction.approval_quorum`); input names are unique and `ActionInput.required` with no `ActionInput.default` needs a value; accepted status codes default to 2xx when empty (`ResponseAction.settings`)
- [ ] T096 [P] [US5] Create `pkg/services/ngalert/responseactions/delete_guard_integration_test.go` with `TestIntegrationDeleteGuard`: deleting an action referenced by a rule gives 409 and lists the rule titles (`RuleResponseAction.action_uid`, US5.5)
- [ ] T097 [P] [US5] Create `pkg/services/ngalert/responseactions/grafana_ops_test.go`: annotation, pause rule (run-on-resolve off by default) and Grafana API request run through the loopback call with the service-account token (research R13); Create silence works for a triggering user without silence permissions in the folder (US5.4)
- [ ] T098 [P] [US5] Create `public/app/features/alerting/unified/response-actions/ActionLibraryPage.test.tsx`, `ActionEditor.test.tsx` and `ActionTestPanel.test.tsx` (Jest, RTL, MSW): Viewers see the library read-only; secure headers show as secure with no value; timeout above 60 blocks save with a clear message; Test shows status, headers and body

### Implementation for User Story 5

- [ ] T099 [US5] Add the validation rules in `pkg/services/ngalert/responseactions/service.go`: timeout 1 to 60 s (`ResponseAction.settings`), accepted status codes default 2xx, quorum 1 to 3 when approval is required (`ResponseAction.approval_quorum`), input name uniqueness and required-without-default rules (`ActionInput.required`, `ActionInput.default`)
- [ ] T100 [US5] Implement the delete guard in `pkg/services/ngalert/responseactions/service.go` and `store.go`: refuse deletion while any `RuleResponseAction.action_uid` references the action and return the referencing rule titles (US5.5)
- [ ] T101 [US5] Implement the Grafana operations annotation, pause rule and Grafana API request in `pkg/services/ngalert/responseactions/grafana_ops.go`, the last through a loopback call with the **Alerting actions** token (research R13, FR-005)
- [ ] T102 [US5] Add library routes `GET /`, `POST /`, `GET /{uid}`, `PUT /{uid}`, `DELETE /{uid}` to `pkg/services/ngalert/api/api_response_actions.go` with the permission matrix of FR-007 and the read shape in which secure headers carry only the `secure` marker (FR-004, `contracts/rest-api.md`)
- [ ] T103 [US5] Create `public/app/features/alerting/unified/response-actions/ActionLibraryPage.tsx` listing actions, read-only for Viewers (FR-007), with the response-buttons setting from T062 on the same page or linked from it
- [ ] T104 [P] [US5] Create `public/app/features/alerting/unified/response-actions/ActionEditor.tsx` with HTTP and Grafana forms: method, URL, headers with secure marking, body, accepted status codes, timeout (max 60), inputs with defaults and required flags, approval with quorum 1 to 3, and the Grafana operation fields (FR-002, FR-005)
- [ ] T105 [US5] Create `public/app/features/alerting/unified/response-actions/ActionTestPanel.tsx` for the Test action: sample or real instance picker and a response view with status, headers and body (FR-006)
- [ ] T106 [US5] Add the **Response actions → Library** navigation entry, toggle-gated, in `public/app/features/alerting/unified/navigation/`

**Checkpoint**: US5 works. The library is managed with the right permissions, secure values never leave the server, and deletion is guarded.

---

## Phase 8: User Story 6 - Place custom response buttons in notification templates (Priority: P3)

**Goal**: Template authors add `responseLink` to notification templates. Invalid operations or parameters give clear errors in the editor and in previews, and the preview shows sample links.

**Independent Test**: Add a `responseLink` for a silence with `scope=labels`, `matchers=region=<value>` and `duration=8h` to a template, preview it, send a notification, and verify the silence matches the given matchers and lasts 8 hours.

### Tests for User Story 6

- [ ] T107 [P] [US6] Create `pkg/services/ngalert/state/template/response_link_test.go`: unknown operation error text per `contracts/notification-payload.md` section 3; malformed duration or matchers error names the parameter; `scope=labels` without matchers is refused; `run` or `approve` in a template with no manual action is refused at render time; a valid `silence` call produces a link whose token carries `dur` 8h and `matchers` `region=<value>`
- [ ] T108 [P] [US6] Extend the template preview tests in `pkg/services/ngalert/api/` for sample-data rendering of response links, and for preview links refused when used (`contracts/notification-payload.md` section 3, FR-029)
- [ ] T109 [P] [US6] Create a Jest test (RTL, MSW) next to the notification template editor component under `public/app/features/alerting/unified/` that shows the `responseLink` error in the editor and in the preview (FR-026)

### Implementation for User Story 6

- [ ] T110 [US6] Register the `responseLink` template function in `pkg/services/ngalert/state/template/funcs.go`, registered only when the toggle is on, producing the signed link for the current instance through `pkg/services/ngalert/responseactions/links.go` with `Response link token.op`, `dur`, `scope`, `matchers` and `comment` (FR-026, `contracts/notification-payload.md` section 3)
- [ ] T111 [US6] Render response links with sample data in the template preview path under `pkg/services/ngalert/api/`, marking them as examples and refusing their use (FR-029)
- [ ] T112 [US6] Show the `responseLink` validation errors in the notification template editor and preview under `public/app/features/alerting/unified/` (FR-026, US6.2)

**Checkpoint**: US6 works. Template authors place custom buttons, and errors are visible.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, API definitions, usage statistics, review gates and final validation across stories

- [ ] T113 [P] Add the OpenAPI definitions for every `/api/alerting/response-actions` route to `pkg/services/ngalert/api/tooling/definitions/`, then run `make swagger-gen`
- [ ] T114 [P] Add the usage statistics for action counts by type, attachments by mode and the share of link-initiated runs (FR-045) to the collector file identified in T010
- [ ] T115 [P] Review the metrics and logs against `contribute/backend/instrumentation.md`: one registration per metric, no action names, rule UIDs or fingerprints as labels, and one log line per run (FR-044)
- [ ] T116 [P] Write user docs under `docs/` (read `docs/AGENTS.md` first): the action library, response links and the no-login path, the manual approval flow, the run history and Copy as curl, the operator settings for retention and the rate cap, the integration recipes listed in the spec assumptions, and the Access Control risk note for the **Alerting actions** identity (spec Assumptions)
- [ ] T117 Run the backend checks: `go test -run TestResponseActions ./pkg/services/ngalert/responseactions/...`, `go test -run TestResponseActions ./pkg/services/ngalert/api/...`, `make test-go-integration-sqlite`, and after `make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres` and the MySQL equivalent; run `make gen-go` if Wire changed and `make lint-go`
- [ ] T118 Run the frontend checks: `pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions`, `pnpm exec jest --no-watch public/app/features/alerting/unified/rule-editor`, `pnpm typecheck`, `pnpm lint`
- [ ] T119 Run the quickstart scenarios 1 to 6 in `specs/001-alert-response-actions/quickstart.md` against a local instance with the toggle on, and record any deviation in the quickstart file
- [ ] T120 Prepare the backend PR and the frontend PR as two separate branches with summaries. Do not run `git push` until a human approves the summary (AGENTS.md Human Review Gates)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 8)**: each depends on Foundational. US1 and US2 are both P1 and can start in parallel after Phase 2. US3 and US4 depend on the run record from US1 (T035). US5 depends on the service skeleton from T022. US6 depends on the signed links from T053
- **Polish (Phase 9)**: depends on the stories it documents

### User Story Dependencies

- **US1 (P1)**: starts after Phase 2. No story dependency. This is the MVP.
- **US2 (P1)**: starts after Phase 2. It uses the link code and the silence path. It does not depend on US1 except that the notification context is shared.
- **US3 (P2)**: depends on US1 (dispatcher, run store) and US2 (links for `run` and `approve`).
- **US4 (P2)**: depends on US1 (runs exist) and US3 (approvals shown on run detail).
- **US5 (P3)**: depends on Phase 2 (service and store). Its library routes are needed by US1 Test in practice, so US1 tests create actions through the store.
- **US6 (P3)**: depends on US2 (signed links) and Phase 2.

### Within Each Story

- Tests come first and must fail before implementation
- Store and model before services, services before handlers, backend before frontend pages that call them
- The story is complete at its checkpoint before the next priority starts

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational verification: T005 to T010 in parallel after T004
- Foundational: T018, T020, T021, T024, T025 in parallel where their files differ
- Each story's test tasks marked [P] run in parallel
- US2 frontend (T062) can run in parallel with its backend tasks
- Once Phase 2 is done, US1 and US2 can run in parallel by different people

---

## Parallel Example: User Story 1

```text
# Tests together:
T026 executor_test.go
T027 dispatcher_retry_test.go
T028 dispatcher_test.go
T029 dispatcher_integration_test.go
T030 ratelimit_test.go
T031 rule attachments integration test
T032 ResponseActionsStep.test.tsx
```

## Parallel Example: User Story 2

```text
# Tests together:
T048 links_test.go
T049 links_handler_test.go
T050 silence_integration_test.go
T051 response_links_test.go (notifier)
T052 ResponseActionsSettings.test.tsx
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (US1)
3. Stop and validate with quickstart scenario 1 (automatic run, one per episode, retries, Test)
4. The MVP is ready for internal review

### Incremental Delivery

1. Setup and Foundational: infrastructure ready
2. US1 (automatic runs) and US2 (chat-only silence): both P1, deliver together if possible
3. US3 (approvals) and US4 (run history): P2
4. US5 (library management) and US6 (template links): P3
5. Polish: docs, OpenAPI, usage stats, validation

### Notes on decisions recorded in this plan

- The four tables in T011 follow `data-model.md`. The plan's "five tables" count is not followed because the link token is not a table.
- Approvals always require a Grafana login (FR-022), so approvals are recorded with source `grafana`. The spec's Slack approval example (US3.6) is handled by keying approvals on the Grafana user, so a repeat across channels returns "Already approved by you". Chat-sourced approval is not implemented in this release. Confirm this with the spec owner.
- Approval requests go to the rule's notification route (T076), since the spec gives no channel.
- The per-org response-buttons flag is stored in the admin configuration table (T011, T059).
- The `fingerprint` filter for `/runs` is added to the contract (T088) for the instance timeline.
- New files beyond the plan's structure: `run` persistence is in `store.go` (T015), `secrets.go` and `template.go`, `curl.go`, `retention.go` and `ratelimit.go`. Each keeps the plan's responsibilities.
