# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests for new functionality (`testing/synctest` instead of sleeps; `TestIntegration*` for the database matrix), and plan.md's Constitution Check and quickstart.md both depend on them.

**Organization**: Tasks are grouped by user story. Spec priorities: US1 and US2 are P1, US3 to US5 are P2, US6 and US7 are P3. **MVP = Phase 3 (US1)**, with Phases 1 and 2.

**Delivery**: Backend and frontend ship as separate pull requests (AGENTS.md; plan.md Structure Decision). Frontend tasks are the ones whose paths begin with `public/app/` or `e2e/`. Backend PRs follow the six-PR split in plan.md. Their grouping is not recorded in this file.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7, required only in user story phases
- Constrained fields cite `data-model.md` as `Entity.field`, so the constraint lives in one place

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, instance settings, permissions and the package skeleton

- [ ] T001 Register the `alertingResponseActions` feature toggle (public preview stage, default off) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` (research.md R-13, FR-052)
- [ ] T002 [P] Add the `[unified_alerting.response_actions]` section to `conf/defaults.ini` with `enabled = false`, `run_retention = 720h`, `executions_per_minute = 60` and an empty `link_base_url` (research.md R-13, FR-043, FR-053)
- [ ] T003 [P] Load the `response_actions` section into the unified alerting settings under `pkg/setting/`, with defaults matching T002, and add a unit test covering the defaults and an override (research.md R-13)
- [ ] T004 [P] Add the access-control action constants `alert.response-actions:read`, `alert.response-actions:write` and `alert.response-actions.approvals:write` in `pkg/services/accesscontrol/models.go` (contracts/http-api.md Permissions)
- [ ] T005 Create the package skeleton `pkg/services/ngalert/responseactions/` with `service.go` (Wire provider stub) and sub-packages `actions/`, `engine/`, `operations/`, `runs/`, `approvals/`, `dispatch/`, `links/templates/` (plan.md Source Code)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, stores, secrets, redaction, link signing and metrics that every story uses. No user story work begins until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Add the four tables, their unique keys and indexes in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` (`response_action`, `response_action_attachment`, `response_action_run`, `response_action_approval`), and add `response_buttons_enabled` (bool, default true) to the admin configuration table in the same migration. Register it in `pkg/services/sqlstore/migrations/ualert/ualert.go`. Use the indexes in data-model.md "Uniqueness" and "Index" (`Run.created_at`, UI filter indexes). The claim is a plain unique key on `(org_id, rule_uid, alert_instance_fingerprint, attachment_uid, episode_started_at)`, not a partial index, because MySQL has none. It is safe because only automatic runs have a non-null `Run.episode_started_at`, and NULLs do not collide in unique keys on SQLite, MySQL or PostgreSQL (data-model.md `Run.episode_started_at`, R-01)
- [ ] T007 [P] Add the models in `pkg/services/ngalert/models/response_action.go` (Action, Attachment, and their read models) and `pkg/services/ngalert/models/response_action_run.go` (Run, ApprovalDecision, response link payload and enums). Cite data-model.md `Action.type`, `Action.operation`, `Attachment.mode`, `Run.trigger`, `Run.requester_source`, `Run.state` (including `not_executed`, R-13 and FR-044), `ApprovalDecision.decision` and `ApprovalDecision.source`
- [ ] T008 [P] Create the action store `pkg/services/ngalert/store/response_action_store.go`: create, read, list, update with optimistic `version` check, and delete, all filtered by `org_id`. Enforce `Action.name` uniqueness within the organisation, and `Action.uid` uniqueness. Cite data-model.md `Action.org_id`, `Action.uid`, `Action.name`, `Action.version`, `Action.created_by`, `Action.updated_by`
- [ ] T009 [P] Create the attachment store `pkg/services/ngalert/store/response_action_attachment_store.go`: list by rule, and replace the rule's list in one transaction. Cite data-model.md `Attachment.org_id`, `Attachment.uid` (unique within rule), `Attachment.rule_uid`, `Attachment.action_uid`, `Attachment.run_on_resolve` and `Attachment.inputs`
- [ ] T010 [P] Create the run store `pkg/services/ngalert/store/response_action_run_store.go`: insert run; conditional state transition `UPDATE ... WHERE uid = ? AND state = ?` that reports rows affected (R-04); count runs created for an organisation since a time (R-05); list with filters; get by uid; delete runs older than a cutoff in batches of at most 500 with their approvals (R-16). Cite data-model.md `Run.uid`, `Run.org_id`, `Run.action_uid`, `Run.rule_uid`, `Run.state`, `Run.created_at`
- [ ] T011 [P] Create the approval store `pkg/services/ngalert/store/response_action_approval_store.go`: insert a decision, mapping a unique-key violation to an "already decided" error, and count decisions for a run. Cite data-model.md `ApprovalDecision.org_id`, `ApprovalDecision.run_uid`, `ApprovalDecision.decided_by` (unique with run), `ApprovalDecision.decision`
- [ ] T012 [P] Add `ResponseButtonsEnabled` to the admin configuration model in `pkg/services/ngalert/models/admin_configuration.go` and read/write it in `pkg/services/ngalert/store/admin_configuration.go`. Default is true. Cite data-model.md "Organisation switch" (`response_buttons_enabled`, R-13)
- [ ] T013 [P] Implement secure-value encryption helpers in `pkg/services/ngalert/responseactions/actions/secure.go` using `pkg/services/secrets`, following the contact-point secure-settings pattern in `pkg/services/ngalert/notifier/crypto.go` (R-06, FR-006). Plaintext must never reach the database. Cite data-model.md `Action.secure_settings`
- [ ] T014 [P] Implement the single redaction function in `pkg/services/ngalert/responseactions/actions/redact.go`. Action read models return `{name, secure: true}` for secure headers, and run records and curl output use the fixed placeholder. This is the only code that produces header values for read models, so SC-005 is checked in one place (R-06, FR-006, FR-040)
- [ ] T015 [P] Implement the action service validation in `pkg/services/ngalert/responseactions/actions/service.go`: `Action.type` and `Action.operation` combinations (FR-007), HTTP method and target, header and body templates must parse, `Action.settings` timeout in (0, 60s] with 10s default, `Action.approval_quorum` required and 1, 2 or 3 when `Action.approval_required` is true, and `Action.inputs` entries with name, type, optional default and required flag (FR-002, FR-003, FR-014)
- [ ] T016 [P] Implement the response-link signer in `pkg/services/ngalert/responseactions/links/signer.go`: key = HMAC-SHA256(`[security] secret_key`, `"alerting-response-links/v1"`); canonical JSON payload with keys `v`, `org`, `rule`, `inst`, `op`, `params`, `iat` in that order; token = unpadded `base64url(payload) "." base64url(signature)`; verification with `hmac.Equal`. Cite data-model.md "Response link" payload and contracts/response-links.md (R-07, FR-030)
- [ ] T017 [P] Write signer tests in `pkg/services/ngalert/responseactions/links/signer_test.go` covering a round trip, each altered field (org, rule, inst, op, params) refused, a corrupted signature refused, and a changed `secret_key` refused (FR-030, R-07)
- [ ] T018 [P] Create the metrics in `pkg/services/ngalert/metrics/response_actions.go`: counter `runs_total` (labels `type`, `trigger`, `state`), histogram `run_duration_seconds` (label `type`), counter `approval_decisions_total` (labels `decision`, `source`), counter `link_uses_total` (label `operation`). Register each once, with fixed label sets only, after reading `contribute/backend/instrumentation.md` (R-14, FR-057)
- [ ] T019 Implement the feature gate in `pkg/services/ngalert/responseactions/service.go`: enabled only when the `alertingResponseActions` toggle and `[unified_alerting.response_actions] enabled` are both on. API and link routes use it and return 404 when it is off (contracts/http-api.md Compatibility; FR-052, FR-053)
- [ ] T020 Add the swagger definitions in `pkg/services/ngalert/api/tooling/definitions/response_actions.go` for the routes in contracts/http-api.md, then run `make swagger-gen` (R-15)
- [ ] T021 Wire the service provider from `pkg/services/ngalert/responseactions/service.go` into the existing ngalert provider set used by `pkg/server/wire.go`, then run `make gen-go` (AGENTS.md Wire DI)
- [ ] T022 Write `TestIntegrationResponseActionsStore` in `pkg/services/ngalert/store/response_action_store_integration_test.go`: the migration runs on SQLite, MySQL and PostgreSQL; `Action.name` and `Action.uid` uniqueness hold per organisation; `Action.version` conflict returns a 409-mapped error; the admin configuration switch defaults to on

**Checkpoint**: Foundation ready. The schema, stores, secrets, redaction, signer and metrics exist.

---

## Phase 3: User Story 1 - Automatically run a fix when an alert starts firing (Priority: P1) 🎯 MVP

**Goal**: An Automatic attachment runs its HTTP action exactly once per alert instance per firing episode, across any number of replicas, and records the run on the instance timeline.

**Independent Test**: Create an HTTP action whose URL and body use alert labels, attach it to a rule in Automatic mode, make one alert instance fire across several evaluations, and confirm the target receives exactly one request built from that instance's labels and a run record appears on the instance timeline. Also confirm a second firing episode produces exactly one more run.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T023 [P] [US1] Add a table-driven episode test in `pkg/services/ngalert/state/response_actions_episode_test.go` using the synctest clock. Cover Normal→Alerting, Pending→Alerting, NoData→Alerting, Error→Alerting (trigger), Recovering→Alerting (same episode, no trigger), and Alerting→Recovering→Normal→Alerting (new episode with a new `StartsAt`). This verifies R-02
- [ ] T024 [P] [US1] Write `TestIntegrationResponseActionsClaim` in `pkg/services/ngalert/store/response_action_run_store_integration_test.go`: two concurrent inserts for the same `(org_id, rule_uid, alert_instance_fingerprint, attachment_uid, episode_started_at)` yield one success; a new `episode_started_at` succeeds; manual and test runs with NULL `episode_started_at` never collide. Run on the SQLite, MySQL and PostgreSQL matrix (R-01, SC-001)
- [ ] T025 [P] [US1] Write the template render tests in `pkg/services/ngalert/responseactions/engine/render_test.go`: target, headers and body rendered from labels, annotations, values, rule UID and title, inputs and the external address; `missingkey=zero` renders an empty string and the recorded request shows the empty value; `urlPathEscape`, `urlQueryEscape` and `jsonString` behave as documented (R-11, FR-005, edge case "template variable is empty")
- [ ] T026 [P] [US1] Write the status and capture tests in `pkg/services/ngalert/responseactions/engine/capture_test.go`: default accepted codes are 2xx; any other status is `failed`; a body over 4 KiB keeps exactly the first 4 KiB, sets `Run.response_body_truncated`, and reads at most 4 KiB + 1 byte (FR-019, US1 scenario 5)
- [ ] T027 [P] [US1] Write the retry tests in `pkg/services/ngalert/responseactions/engine/retry_test.go` using synctest. Automatic runs retry twice on a network error or 5xx, with 2 s then 8 s backoff, and `Run.attempts` counts attempts. Manual, link and test runs are never retried, and a 4xx is never retried (FR-018, R-03)
- [ ] T028 [P] [US1] Write the redirect tests in `pkg/services/ngalert/responseactions/engine/redirect_test.go`: the final address is recorded (FR-017); on a cross-host redirect, secure headers are removed from the retried request and the run notes that they were dropped (R-06)
- [ ] T029 [P] [US1] Write the automatic dispatch tests in `pkg/services/ngalert/responseactions/dispatch/automatic_test.go`: a new firing episode claims once and submits once; later evaluations of the same episode create nothing; a rate-limited episode records `not_executed`; a broken attachment (missing action) does not run (FR-012, US1 scenarios 1 to 3)
- [ ] T030 [P] [US1] Add a test case in `pkg/services/ngalert/schedule/alert_rule_test.go`: dispatch is called only for new firing-episode transitions, and evaluation does not wait for the dispatch to finish (plan.md Performance Goals)

### Verification for User Story 1 (research.md "Verify" items)

- [ ] T031 [US1] Verify the webhook client constructor in the pinned `github.com/grafana/alerting` module (run `go mod download github.com/grafana/alerting` and read the webhook client factory). Record the result in research.md R-11. If the constructor is not exported, build an equivalent client from the same settings in `pkg/services/ngalert/responseactions/engine/client.go`, and add a test there that asserts the same proxy and TLS behaviour as the webhook contact point
- [ ] T032 [US1] Verify that the history query filters in `pkg/services/ngalert/state/historian/annotation*.go` accept the annotation types `response_action.run` and `response_action.ack`. Extend the filters if they reject them. Record the result in research.md R-09

### Implementation for User Story 1

- [ ] T033 [US1] Implement the template renderer in `pkg/services/ngalert/responseactions/engine/render.go` with `text/template`, `missingkey=zero` and the three functions. Render the method, target address, headers and body separately, after input validation (R-11). Makes T025 pass
- [ ] T034 [US1] Implement the HTTP send in `pkg/services/ngalert/responseactions/engine/send.go` using the client from T031, with a 10 s default and 60 s maximum timeout, following redirects (FR-003, FR-017, FR-056). Do not add any command-execution path (FR-055)
- [ ] T035 [US1] Implement body capture and status acceptance in `pkg/services/ngalert/responseactions/engine/capture.go`. Makes T026 pass
- [ ] T036 [US1] Implement cross-host redirect handling in `pkg/services/ngalert/responseactions/engine/redirect.go`: strip secure headers on a cross-host hop and record that they were dropped. Makes T028 pass
- [ ] T037 [US1] Implement the retry policy in `pkg/services/ngalert/responseactions/engine/retry.go`: automatic runs only, 2 s then 8 s, counting `Run.attempts`. Makes T027 pass
- [ ] T038 [US1] Implement the run recorder in `pkg/services/ngalert/responseactions/runs/record.go`. It writes the request as sent with secure header values already replaced by the T014 placeholder, and writes `Run.request_method`, `Run.request_final_url`, `Run.request_headers`, `Run.request_body`, `Run.response_status`, `Run.response_headers`, `Run.response_body` (4 KiB), `Run.response_body_truncated`, `Run.duration_ms` and `Run.error`, as data-model.md specifies for each. It emits one info log line per run without secure values (FR-058), and it increments `runs_total` and `run_duration_seconds`
- [ ] T039 [US1] Implement the claim and lease in `pkg/services/ngalert/responseactions/runs/service.go`: insert the claim through the T010 store, run executions on a bounded in-process worker pool, renew `Run.lease_expires_at` while an attempt is in flight, and move state through conditional updates (R-03, R-01)
- [ ] T040 [US1] Implement the per-organisation rate limiter in `pkg/services/ngalert/responseactions/runs/ratelimit.go`: count runs created in the last minute for the organisation; above `executions_per_minute` record a run with `Run.state` = `not_executed` and the message "rate limit exceeded" (R-05, FR-053)
- [ ] T041 [US1] Implement the episode claim in `pkg/services/ngalert/responseactions/runs/claim.go`: insert the automatic run row through the T010 store and return "already claimed" on a unique-key violation, which is not an error. Makes T024 pass
- [ ] T042 [US1] Implement the sweeper in `pkg/services/ngalert/responseactions/runs/sweeper.go`: a `running` run whose `Run.lease_expires_at` has passed moves to `failed` with the error "interrupted; not retried". Register the sweeper in the ngalert periodic loop next to the retention job (R-03)
- [ ] T043 [US1] Implement automatic dispatch in `pkg/services/ngalert/responseactions/dispatch/automatic.go`: on a new firing episode (R-02), for each `automatic` attachment, check the rate limit, insert the claim with the episode `StartsAt`, and submit to the pool without blocking evaluation. Skip broken attachments. Cite data-model.md `Attachment.mode` and `Run.trigger`. Makes T029 pass
- [ ] T044 [US1] Hook dispatch into `pkg/services/ngalert/schedule/alert_rule.go` after `ProcessEvalResults`, passing only new firing-episode transitions. Makes T030 pass
- [ ] T045 [US1] Implement attachment validation in `pkg/services/ngalert/responseactions/actions/attachments.go`: every required input of the action must be present, and the error names the missing inputs (FR-014). Derive `broken` when the action no longer exists. Cite data-model.md `Attachment.inputs`, `Attachment.action_uid` and `Attachment.uid`
- [ ] T046 [US1] Implement the action REST handlers in `pkg/services/ngalert/api/api_response_actions.go` for `GET /actions`, `POST /actions`, `GET /actions/{uid}`, `PUT /actions/{uid}` and `DELETE /actions/{uid}`, with `alert.response-actions:read` and `:write` checks, write-only `secureHeaders`, 409 on a stale `Action.version`, and the delete response returning the affected attachment count (contracts/http-api.md)
- [ ] T047 [US1] Implement the attachment REST handlers in `pkg/services/ngalert/api/api_response_actions.go` for `GET /rules/{ruleUID}/attachments` and `PUT /rules/{ruleUID}/attachments`, requiring rule read and write plus action read. A missing input returns 400 naming it (contracts/http-api.md)
- [ ] T048 [US1] Register the authenticated routes in `pkg/services/ngalert/api/api.go`, behind the T019 gate
- [ ] T049 [US1] Extend `pkg/services/ngalert/api/api_ruler.go` to accept and return `responseActions` on the rule API. An omitted list keeps attachments; an explicit empty list clears them (contracts/http-api.md Compatibility, FR-015)
- [ ] T050 [US1] Extend `pkg/services/ngalert/provisioning/alert_rules.go` so file provisioning accepts and exports attachments using the same model (FR-015)
- [ ] T051 [US1] Add the `responseActions` field to the AlertRule spec in `apps/alerting/rules/kinds/v1beta1/`, run `make gen-cue`, and map the field to and from the attachment model in `pkg/registry/apps/alerting/rules/alertrule/` (FR-015, plan.md)
- [ ] T052 [US1] Cascade attachment removal in `pkg/services/ngalert/store/rules/` in the same transaction as the rule delete. Keep the rule's runs (R-12, data-model.md "Retention and deletion")
- [ ] T053 [US1] Write run state changes to the alert timeline in `pkg/services/ngalert/state/historian/annotation_response_actions.go` as annotations of type `response_action.run`, with tags for rule UID, instance fingerprint, action UID, run UID, trigger and state (R-09, FR-041)
- [ ] T054 [US1] Write REST tests in `pkg/services/ngalert/api/api_response_actions_test.go`: create, read, update, delete, 409 on a stale version, 404 with the feature off, no read model contains a secure value, and an attachment PUT with a missing input is refused naming it (contracts/http-api.md)

### Frontend for User Story 1

- [ ] T055 [US1] Verify whether `@grafana/api-clients` generates the response-actions group from the swagger output from T020. Record the result in research.md R-15. If it does not, use `enhanceEndpoints` on the generated base, as public/app/features/alerting/unified/AGENTS.md requires
- [ ] T056 [US1] Create the RTK Query endpoints for the response-actions group in `public/app/features/alerting/unified/response-actions/api/` (generated client or `enhanceEndpoints` per T055)
- [ ] T057 [US1] Add the Response actions step to the rule editor in `public/app/features/alerting/unified/response-actions/attach/` (choose action, fill inputs, Automatic or Manual mode, run on resolve), and extend `public/app/features/alerting/unified/rule-editor/` to show it (FR-010, FR-011). Block attachment while a required input is empty (FR-014)
- [ ] T058 [US1] Add the attach step tests in `public/app/features/alerting/unified/response-actions/attach/AttachStep.test.tsx` (React Testing Library and MSW, following `frontend-testing-strategy`)
- [ ] T059 [US1] Render `response_action.run` entries on the alert instance timeline in `public/app/features/alerting/unified/` (the existing history renderer), without any state-change handling (R-09 verify)

**Checkpoint**: User Story 1 is fully functional. An automatic action runs once per firing episode and its run appears on the timeline.

---

## Phase 4: User Story 2 - Silence or acknowledge an alert from Slack, Teams or email without logging in (Priority: P1)

**Goal**: Response links for Acknowledge and Silence open a confirmation page with no login. Confirmation creates the silence or acknowledgement and attributes it to the chat user. GET requests never change state.

**Independent Test**: Build a Silence 4h link for a rule instance, open it with no session, confirm that nothing has changed, then confirm and check the silence has the instance's matchers, a 4h duration and the chat display name as actor on the timeline.

### Tests for User Story 2 ⚠️

- [ ] T060 [P] [US2] Write the silence operation tests in `pkg/services/ngalert/responseactions/operations/silence_test.go`: duration defaults to 1h when absent; zero, negative or unparseable is refused with a message; scope `instance` (default), `rule` and `labels` create the expected matchers; the actor is recorded (FR-034, FR-035, contracts/response-links.md)
- [ ] T061 [P] [US2] Write the acknowledgement tests in `pkg/services/ngalert/responseactions/operations/ack_test.go`: an annotation of type `response_action.ack` is written with rule, fingerprint and actor tags; alert state and notification routing are unchanged (FR-033)
- [ ] T062 [P] [US2] Write the GET and POST handler tests in `pkg/services/ngalert/responseactions/links/handlers_test.go`: GET shows the confirmation page and changes no silence or acknowledgement (FR-031); POST for `ack` and `silence` works with no session (FR-029); `link_uses_total` increments
- [ ] T063 [P] [US2] Write the refusal tests in `pkg/services/ngalert/responseactions/links/refusal_test.go`: a bad signature returns the generic 404; a deleted rule returns 404; an organisation with the switch off returns 403 with the message from contracts/response-links.md and changes nothing; a resolved alert instance's link still works (FR-030, FR-038, edge cases)

### Verification for User Story 2

- [ ] T064 [US2] Verify the R-08 hook in the pinned `github.com/grafana/alerting` module (`go mod download github.com/grafana/alerting`). Check for a template-data hook or default-template override that can add the four default buttons and `responseLinks`. Record the outcome in research.md R-08. If the hook is missing, record it as a cross-repository dependency that blocks T076 and T077

### Implementation for User Story 2

- [ ] T065 [US2] Implement the link builder in `pkg/services/ngalert/responseactions/links/build.go`: URL `<link_base_url>/alerting/response/<token>`, where an empty `link_base_url` uses the Grafana external address. Fill the payload from the org, rule UID, instance fingerprint and operation parameters (contracts/response-links.md URL format). Makes the signer (T016) usable
- [ ] T066 [US2] Implement the silence operation in `pkg/services/ngalert/responseactions/operations/silence.go` through the existing silence service. Scopes are `instance` (matchers equal the instance labels), `rule` (matcher on the rule identifier) and `labels` (the link's matchers). Duration defaults to 1h. Makes T060 pass
- [ ] T067 [US2] Implement the acknowledgement in `pkg/services/ngalert/responseactions/operations/ack.go`, writing the T061 annotation. Makes T061 pass
- [ ] T068 [US2] Implement verification in `pkg/services/ngalert/responseactions/links/verify.go`: parse the token, verify the signature (T016), match org, rule and instance, check the operation, confirm the rule exists, and read the organisation switch (T012) on every request (FR-030, FR-038, SC-009)
- [ ] T069 [P] [US2] Create the confirmation and result templates in `pkg/services/ngalert/responseactions/links/templates/confirm.html` and `result.html`, using `html/template`. Every label and actor value is escaped (contracts/response-links.md Security properties)
- [ ] T070 [US2] Implement the handlers in `pkg/services/ngalert/responseactions/links/handlers.go`: GET renders the confirmation page with no state change; POST for `ack` and `silence` performs the operation and shows the result and actor; a verification failure returns the generic 404; an organisation switch off returns 403; `link_uses_total` increments. Makes T062 and T063 pass
- [ ] T071 [US2] Register the public routes `GET /alerting/response/:token` and `POST /alerting/response/:token` in `pkg/services/ngalert/api/api.go` without session middleware, behind the T019 gate
- [ ] T072 [US2] Write the end-to-end handler test `TestIntegrationResponseLinkSilence` in `pkg/services/ngalert/responseactions/links/handlers_integration_test.go`: a link created for one instance creates the silence with the expected matchers and duration, and the timeline records the chat display name (quickstart 5.4)
- [ ] T073 [US2] Write the default button and `responseLinks` assembly in `pkg/services/ngalert/responseactions/links/notification.go`, producing the keys `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<attachment-uid>`, and returning nothing when the organisation switch is off (contracts/notification-surfaces.md, FR-027, FR-028)
- [ ] T074 [US2] Write the payload tests in `pkg/services/ngalert/responseactions/links/notification_test.go`: the four default keys are present when on; `responseLinks` is omitted when off; `run_<attachment-uid>` keys use the attachment UID, not the action name
- [ ] T075 [US2] BLOCKED on T064: wire T073 into the default Slack, Teams and email buttons and the webhook `responseLinks` object in the external `github.com/grafana/alerting` integration payloads. This is a cross-repository change and is not made in this repository. If T064 finds no hook, record the blocker in research.md R-08 and stop this task there

**Checkpoint**: User Story 2 works for the link flow. Default buttons wait on the external module (T075).

---

## Phase 5: User Story 3 - Run an action on demand from the alert, with approval for risky changes (Priority: P2)

**Goal**: A Manual action runs from the alert instance or from a notification. An action that requires approval waits in *Pending approval* until the quorum of distinct eligible approvers approves it, with the run executed in the same request as the final approval.

**Independent Test**: Mark an action as requiring two approvals, attach it in Manual mode, run it from the alert instance, and confirm it stays pending with no request sent, that the requester cannot approve, that a second distinct approver executes it, and that a repeat press reads "Already approved by you".

### Tests for User Story 3 ⚠️

- [ ] T076 [P] [US3] Write the approval service tests in `pkg/services/ngalert/responseactions/approvals/service_test.go`: the requester cannot approve (FR-021); a user without the approve permission is refused; a repeat decision returns "Already approved by you" with no error (FR-024); a quorum of 2 needs two distinct approvers; reject ends in `rejected` and never executes (FR-026); after 2 h the run is `expired` and cannot be approved or executed (FR-023). Use synctest
- [ ] T077 [P] [US3] Write `TestIntegrationResponseActionsApprovalCAS` in `pkg/services/ngalert/responseactions/approvals/cas_integration_test.go`: concurrent final approvals on two service instances execute the run exactly once (SC-004), on the SQLite, MySQL and PostgreSQL matrix
- [ ] T078 [P] [US3] Write the manual dispatch tests in `pkg/services/ngalert/responseactions/dispatch/manual_test.go`: no approval means `running` immediately with the requester recorded; approval required means `pending_approval`, no request sent, and `Run.expires_at` = created + 2 h; the caller needs permission to view the instance (FR-049); each request is a separate run (FR-013)
- [ ] T079 [P] [US3] Write the link run and approve tests in `pkg/services/ngalert/responseactions/links/run_approve_test.go`: GET shows a confirmation for `run` and `approve`; POST without login redirects to login and returns to the same token; after login the run is created with trigger `link` (FR-025, FR-029)

### Implementation for User Story 3

- [ ] T080 [US3] Implement the manual dispatch in `pkg/services/ngalert/responseactions/dispatch/manual.go`: copy `Run.requires_approval` and `Run.quorum` from the action, set `Run.expires_at` for pending runs, and run through the rate limiter (T040). Makes T078 pass
- [ ] T081 [US3] Implement the approval service in `pkg/services/ngalert/responseactions/approvals/service.go`. It checks the approve permission (FR-021), refuses the requester, inserts the decision (T011), and on a repeat returns "Already approved by you" or "Already rejected by you". Once the count reaches `Run.quorum`, it moves the run to `approved` with a conditional update that also requires `Run.expires_at > now`, and executes in the same request. Rejection is a conditional update to `rejected`. Makes T076 pass
- [ ] T082 [US3] Implement expiry in `pkg/services/ngalert/responseactions/approvals/expiry.go`: a lazy check on every approve, reject and read, and a sweep that moves expired `pending_approval` runs to `expired` with a conditional update. Register the sweep in `runs/sweeper.go` (T042)
- [ ] T083 [US3] Implement the execute-after-quorum step in `pkg/services/ngalert/responseactions/approvals/execute.go`: once the T081 conditional update wins, submit the run to the worker pool (T039) and wait for its result in the same request, so the approver sees it (FR-022). Makes T077 pass
- [ ] T084 [US3] Record `approval_decisions_total` in `pkg/services/ngalert/responseactions/approvals/service.go` (labels `decision` and `source` only)
- [ ] T085 [US3] Implement `POST /runs` and `POST /runs/{uid}/decisions` in `pkg/services/ngalert/api/api_response_actions.go` with the status mapping in contracts/http-api.md: 201; 429 with a `not_executed` run; 403 for the requester; 409 for expired or no-longer-pending runs; 200 with the message for a repeat decision
- [ ] T086 [US3] Extend `pkg/services/ngalert/responseactions/links/handlers.go` (new file `links/run_approve.go`) for `run` and `approve` links: GET confirms; POST requires Grafana login, redirects through login, and then creates a manual run with trigger `link` or records the decision with source `grafana` (FR-025, FR-029). Makes T079 pass
- [ ] T087 [US3] Add the run action and notification button assembly in `pkg/services/ngalert/responseactions/links/notification.go`: one `Run: <action name>` button for each manual attachment, keyed `run_<attachment-uid>` (FR-027, FR-028). Blocked by T064 for the external module, in the same way as T075
- [ ] T088 [US3] Create the Approve and Reject controls component in `public/app/features/alerting/unified/response-actions/runs/RunApprovalControls.tsx`. It calls the decisions endpoint, shows "Already approved by you" on a repeat, and shows Expired for expired runs (FR-024, edge case). Depends on T056
- [ ] T089 [US3] Add the Run action menu entry on the alert instance view and the alert list in `public/app/features/alerting/unified/response-actions/instance/RunActionMenu.tsx`, which calls `POST /runs` and shows the pending state (FR-013). Depends on T056
- [ ] T090 [US3] Add the component tests in `public/app/features/alerting/unified/response-actions/instance/RunActionMenu.test.tsx` and `runs/RunApprovalControls.test.tsx`

**Checkpoint**: User Story 3 works. Manual runs and approval quorum hold under concurrency.

---

## Phase 6: User Story 4 - Read the full record of what ran (Priority: P2)

**Goal**: Any viewer of a rule can read its run history: the full run record with the request as sent (secure values redacted), a copy as curl, filters on the organisation-wide Runs page, and retention.

**Independent Test**: Produce one run of each trigger type, open the run detail as a Viewer on the rule's folder, confirm every FR-039 field is present, and use Copy as curl to reproduce the request.

### Tests for User Story 4 ⚠️

- [ ] T091 [P] [US4] Write the curl tests in `pkg/services/ngalert/responseactions/engine/curl_test.go`: the method, final address, headers and body as sent; secure values replaced with the placeholder (FR-042, SC-005)
- [ ] T092 [P] [US4] Write the read-path redaction test in `pkg/services/ngalert/responseactions/actions/read_paths_test.go`: the action read, action list, run list, run detail, curl and action API outputs contain no secure value (SC-005, R-06 verify)
- [ ] T093 [P] [US4] Write the retention tests in `pkg/services/ngalert/responseactions/runs/retention_test.go` using synctest: runs older than `run_retention` are deleted in batches of at most 500 along with their approvals; deletion is idempotent; deleted runs are not listed (FR-043, US4 scenario 5)
- [ ] T094 [P] [US4] Write the run read API tests in `pkg/services/ngalert/api/api_response_actions_runs_test.go`: the `ruleUID`, `actionUID`, `state` and `trigger` filters; a rule viewer can read runs (FR-048); the detail includes approvals (FR-039)

### Implementation for User Story 4

- [ ] T095 [US4] Implement the curl renderer in `pkg/services/ngalert/responseactions/engine/curl.go`. Makes T091 pass
- [ ] T096 [US4] Implement the run read model and queries in `pkg/services/ngalert/responseactions/runs/read.go`: detail with approvals and decisions, list with filters and cursor, and every value passed through the T014 redaction. Makes T092 pass
- [ ] T097 [US4] Implement the retention job in `pkg/services/ngalert/responseactions/runs/retention.go` using the T010 batched delete. Register it in the ngalert periodic loop next to the T042 sweeper. Makes T093 pass
- [ ] T098 [US4] Implement `GET /runs`, `GET /runs/{uid}` and `GET /runs/{uid}/curl` in `pkg/services/ngalert/api/api_response_actions.go` with rule-read permission (contracts/http-api.md). Makes T094 pass
- [ ] T099 [US4] Create the organisation-wide Response actions → Runs page with rule, action and state filters in `public/app/features/alerting/unified/response-actions/runs/RunsPage.tsx`. Depends on T056
- [ ] T100 [US4] Create the run detail page in `public/app/features/alerting/unified/response-actions/runs/RunDetailPage.tsx` showing every FR-039 field, the redacted secure header placeholder, the approval controls from T088, and a Copy as curl button. Depends on T098
- [ ] T101 [US4] Add the Runs tab to the rule detail page in `public/app/features/alerting/unified/rule-details/`, filtered to the rule (FR-041)
- [ ] T102 [US4] Add the frontend tests in `public/app/features/alerting/unified/response-actions/runs/RunsPage.test.tsx` and `RunDetailPage.test.tsx`, asserting the visible fields and that no secret value appears

**Checkpoint**: User Story 4 works. Every run is readable and reproducible, and no secret is shown.

---

## Phase 7: User Story 5 - Build and test actions in the library (Priority: P2)

**Goal**: Authors create, edit, test and delete actions in the organisation library. Test goes through the real engine. Grafana built-in operations run as the dedicated identity. Read-only users can see the library but cannot change it.

**Independent Test**: As an Editor, create an HTTP action and a built-in silence action, test each against a real alert instance, and confirm the displayed response matches the engine's. Then confirm a Viewer can list actions but cannot see or change a secure value.

### Tests for User Story 5 ⚠️

- [ ] T103 [P] [US5] Write the test-action tests in `pkg/services/ngalert/responseactions/actions/test_run_test.go`: `POST /actions/{uid}/test` accepts a real instance or a sample; the run has trigger `test`; retries are off; the run counts toward the rate limit (FR-009, US5 scenario 1)
- [ ] T104 [P] [US5] Write the permission tests in `pkg/services/ngalert/api/api_response_actions_permissions_test.go`: a read-only user can list and read but not create, edit, test or delete (FR-045, FR-046); a viewer never sees secure values
- [ ] T105 [P] [US5] Write the attachment and broken-action tests in `pkg/services/ngalert/responseactions/actions/attachments_test.go`: a missing required input is refused and named (FR-014); a deleted action leaves its attachment broken and not runnable; the delete returns the affected count (US5 scenario 5)
- [ ] T106 [P] [US5] Write the identity tests in `pkg/services/ngalert/responseactions/operations/identity_test.go`: the org-level identity `grafana_response_actions` is created on demand with the Admin role and does not depend on the action author (FR-008)

### Verification for User Story 5

- [ ] T107 [US5] Verify that `pkg/services/serviceaccounts` can create a service-account token for an internal caller, and that the token can be rotated without a restart. Record the result in research.md R-10

### Implementation for User Story 5

- [ ] T108 [US5] Implement the identity provisioning in `pkg/services/ngalert/responseactions/operations/identity.go`, mirroring `SchedulerUserFor` in `pkg/services/ngalert/schedule/alert_rule.go` (`IsServiceAccount: true`, `OrgRole: Admin`). Makes T106 pass
- [ ] T109 [US5] Implement the built-in operations `pause_rule` and `add_annotation` in `pkg/services/ngalert/responseactions/operations/pause.go` and `annotation.go`, through the existing rule and annotation services. Validate their parameter templates at save time (data-model.md `Action.operation`, `Action.settings`)
- [ ] T110 [US5] Implement the general Grafana API request in `pkg/services/ngalert/responseactions/operations/apirequest.go`, sent through the engine to the Grafana external address with the service-account token stored as a secure header value (R-06, R-10). Rotate the token as T107 verifies
- [ ] T111 [US5] Implement the dispatch from `grafana_operation` types to operations in `pkg/services/ngalert/responseactions/operations/dispatch.go`, reusing the silence operation (T066)
- [ ] T112 [US5] Implement the test path in `pkg/services/ngalert/responseactions/actions/test.go`: a real instance or a sample, the same engine as real runs, trigger `test`, no retries. Makes T103 pass
- [ ] T113 [US5] Implement `POST /actions/{uid}/test` in `pkg/services/ngalert/api/api_response_actions.go`, requiring `alert.response-actions:write`, and passing the real instance check (rule read permission)
- [ ] T114 [US5] Create the action library list and editor in `public/app/features/alerting/unified/response-actions/library/`: inputs, secure headers shown only as "secure", approval quorum, operation type, and a Test button (FR-002 to FR-004, FR-009). Depends on T056
- [ ] T115 [US5] Add the library tests in `public/app/features/alerting/unified/response-actions/library/ActionEditor.test.tsx`: a secure value is never shown, and read-only users cannot create, edit, test or delete

**Checkpoint**: User Story 5 works. Authors can test and build actions, and read-only users see only what they should.

---

## Phase 8: User Story 6 - Customise chat buttons in notification templates (Priority: P3)

**Goal**: Notification template authors can add response buttons (`responseAck`, `responseSilence`, `responseRun`) with parameters. Invalid calls are reported when the template is saved or previewed, and the preview renders them against sample data.

**Independent Test**: Add a custom silence link with a scope and matchers to a template, preview it, send a notification through it, and confirm the button creates a silence with those matchers and duration.

### Tests for User Story 6 ⚠️

- [ ] T116 [P] [US6] Write the template function tests in `pkg/services/ngalert/state/template/response_links_test.go`: `responseSilence "8h" "region" "eu-west-1"`; a missing duration defaults to 1h; an unknown function, parameter or scope is reported with a message naming the part; `responseRun` with a nonexistent attachment is reported (FR-036, contracts/notification-surfaces.md)
- [ ] T117 [P] [US6] Write the validation tests in `pkg/services/ngalert/notifier/templates_response_links_test.go`: validation runs on save and on preview; the preview renders the link against sample data (FR-037)

### Implementation for User Story 6

- [ ] T118 [US6] Implement `responseAck`, `responseSilence` and `responseRun` in `pkg/services/ngalert/state/template/funcs.go`, using the T065 builder and the named parameters in contracts/notification-surfaces.md. Makes T116 pass
- [ ] T119 [US6] Add validation of response-link calls on template save and preview in `pkg/services/ngalert/notifier/templates.go`. Makes T117 pass
- [ ] T120 [US6] Verify that the existing template preview endpoint renders the new functions against sample data. Extend the preview only if the existing endpoint does not render them
- [ ] T121 [US6] Show the validation messages from template save and preview in the existing notification template editor under `public/app/features/alerting/unified/`

**Checkpoint**: User Story 6 works. Authors get clear validation for response buttons in templates.

---

## Phase 9: User Story 7 - Turn response actions on and off (Priority: P3)

**Goal**: Operators can enable the feature and set retention and rate limits. Organisation administrators can switch response buttons off for their organisation without changing any rule.

**Independent Test**: With the feature off, confirm no Response actions entry, rule step or response button appears. Turn it on and confirm they appear. Turn response buttons off for one organisation and confirm its links are refused while another organisation's links still work.

### Tests for User Story 7 ⚠️

- [ ] T122 [P] [US7] Write the toggle-off tests in `pkg/services/ngalert/api/api_response_actions_toggle_test.go`: every route returns 404, and the rule API and rule resource show no `responseActions` field when the feature is off (contracts/http-api.md Compatibility)
- [ ] T123 [P] [US7] Write the per-organisation switch test in `pkg/services/ngalert/responseactions/links/org_switch_test.go`: organisation A's links are refused with 403 while organisation B's still work, and a change takes effect on the next request (SC-009)
- [ ] T124 [P] [US7] Write the rate-limit tests in `pkg/services/ngalert/responseactions/runs/ratelimit_test.go` using synctest: runs above the limit are recorded as `not_executed` with "rate limit exceeded", and manual callers receive 429 (FR-053)
- [ ] T125 [P] [US7] Write `TestIntegrationResponseActionsRateLimitAcrossReplicas` in `pkg/services/ngalert/responseactions/runs/ratelimit_integration_test.go`: two service instances on one database share the count

### Implementation for User Story 7

- [ ] T126 [US7] Extend the existing organisation admin configuration API in `pkg/services/ngalert/api/` so an administrator can set `responseButtonsEnabled`. Restrict it to organisation administrators. Depends on T012
- [ ] T127 [US7] Apply the toggle to the frontend: hide the Response actions navigation entry, the rule editor step and the response buttons when `config.featureToggles.alertingResponseActions` is off. Depends on T056
- [ ] T128 [US7] Add the response buttons switch to the alerting admin settings in `public/app/features/alerting/unified/`. Depends on T126
- [ ] T129 [US7] Make the rate limit in `pkg/services/ngalert/responseactions/runs/ratelimit.go` return 429 to manual callers and show the `not_executed` record in the run list (FR-053). Makes T124 and T125 pass

**Checkpoint**: User Story 7 works. Operators and organisation admins control the feature.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story checks, audits and documentation

- [ ] T130 [P] Add the retry idempotency note and the notification recipes to the response actions documentation (spec edge case; Assumptions "Retry risk"). Follow `docs/AGENTS.md`. The Docs workstream owns the full docs (spec Assumptions)
- [ ] T131 [P] Run `make swagger-gen` and confirm `pkg/services/ngalert/api/tooling/definitions/response_actions.go` matches every route in contracts/http-api.md
- [ ] T132 Audit SC-005 across every read path and log line: action API, run API, curl output, timeline annotations and server logs contain no secure value (quickstart 5.1 and 5.6)
- [ ] T133 Review the metrics against `contribute/backend/instrumentation.md`: label values are fixed sets only, and no rule UID, action name or label value is a label (R-14)
- [ ] T134 [P] Run `make lint-go`, `pnpm lint` and `pnpm typecheck`, and fix the findings in the files this feature touches
- [ ] T135 Run quickstart sections 2 and 3 (generation, build, unit and integration tests) and record the results
- [ ] T136 [P] Write the Playwright flow for attach, test and run in `e2e/` (quickstart section 3, frontend)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup, and blocks all user stories
- **User Stories (Phase 3 to 9)**: All depend on Foundational. US1 is the MVP. US2 is independent of US1 except for the shared signer and silence operation, and T079 and T086 (US3) depend on US2's handlers
- **Polish (Final Phase)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent
- **US2 (P1)**: Starts after Foundational. Independent of US1 except for the shared link handler surface
- **US3 (P2)**: Depends on US1 (run records, rate limiter) and US2 (link handlers)
- **US4 (P2)**: Depends on US1 (run records). Independent of US2 and US3 except for approval controls (T088 is used by T100)
- **US5 (P2)**: Depends on US1 (engine, library REST) and US2 (silence operation)
- **US6 (P3)**: Depends on US2 (builder, default links)
- **US7 (P3)**: Depends on US1 (gate and rate limiter) and US2 (organisation switch)

### Within Each User Story

- Tests are written first and must fail before implementation
- Models and stores before services, services before handlers, handlers before frontend
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup tasks T002 to T004 can run in parallel
- Foundational stores T008 to T012 and models T007 can run in parallel (different files)
- Within each story, tests marked [P] can run in parallel
- Frontend tasks for a story can start once T056 (the RTK Query layer) is done

---

## Notes

- Frontend and backend tasks ship in separate pull requests (AGENTS.md; spec Assumptions). Keep the frontend tasks out of backend PRs
- Tasks marked "Verify" record their outcome in the named research.md section. Do not skip them, because research.md says the checks are scheduled here
- T075 and T087 are cross-repository work in `github.com/grafana/alerting`. Notification buttons and `responseLinks` are blocked until that change is merged
- Do not add comments that contain links to code (AGENTS.md)
- Do not push until a human reviews the changes (AGENTS.md Human Review Gates)

### Decisions recorded while generating these tasks

- The claim key in data-model.md is a plain unique key, not a partial index (T006). MySQL has no partial indexes, and NULLs in the key never collide
- The action library REST API (CRUD) is in US1 because the US1 test needs an action to exist. US5 adds the test endpoint, the built-in operations and the library UI
- Rule API, file provisioning and the rule resource (FR-015) are in US1, since attachments are created there
- Test tasks are included, because AGENTS.md and plan.md require them
