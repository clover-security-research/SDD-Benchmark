---
description: "Implementation tasks for Alert Response Actions"
---

# Tasks — Alert Response Actions

**Inputs** [Specification](spec.md), [Plan](plan.md), [Research](research.md), [Data model](data-model.md), [Interface contracts](contracts/interfaces.md), [Validation guide](quickstart.md)

Paths are repository-relative unless they name a design artifact. `[P]` identifies tasks whose files can be worked on concurrently after their prerequisites are met. Proposed filenames locate new work. Contract and behavior tests in each story define the expected results before implementation.

## Phase 1 — Setup

- [ ] T001 [P] Register the preview-off alertingResponseActions flag in `pkg/services/featuremgmt/registry.go` and regenerate the toggle outputs.
- [ ] T002 [P] Add operator settings for destination scope, attempt limits, history retention and capability validity in `conf/defaults.ini` and `pkg/setting/setting_unified_alerting.go`, using the plan and specification defaults.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Define the versioned request, response, error and secure-header mutation schemas in `pkg/services/ngalert/api/response_actions.openapi.yaml` from `contracts/interfaces.md`, including run decisions, settings and curl.
- [ ] T004 [P] Define independent library read, library write and eligible human approval grants in `pkg/services/ngalert/accesscontrol/roles.go` and rule-scope checks in `pkg/services/ngalert/accesscontrol/rules.go`, including current-rule and surviving-folder authorization.
- [ ] T005 [P] Define domain types and state transitions in `pkg/services/ngalert/responseactions/model/types.go` using `data-model.md` definitions for `Action`, `Secure header`, `Rule attachment`, `Instance cursor and episode`, `Run`, `Decision`, `Attempt`, `Response capability` and `Acknowledgement`. Apply the field mappings in this checklist when implementing persistence and behavior.
- [ ] T006 Add org-qualified schema, foreign references, uniqueness and lookup indexes for the library, episode cursors, runs, votes, attempts, capabilities, acknowledgements and org policy in `pkg/services/sqlstore/migrations/ualert/response_actions.go` and register in `pkg/services/sqlstore/migrations/ualert/ualert.go`. Use the identity and relationship definitions in `data-model.md` and verify additive changes on SQLite, PostgreSQL and MySQL.

## Phase 3 — US1 Configure and run a response from an alert (P1, MVP)

**Goal** Editors manage reusable actions and test or attach them to Grafana-managed rules. Authorized responders can launch a manual run, and scheduling observes firing and resolution.

**Independent test** Test sample and real alert data against a controlled destination. Start a manual run, compare Editor and Viewer permissions, then fire two instances over ten evaluations on three replicas. Verify one run per instance and attachment for each episode, with exactly one separate resolve run only when enabled, including Manual mode.

### Tests

- [ ] T007 [P] [US1] Cover CRUD, revision conflicts, authorized sample and real tests, manual launch and permission/error contracts in `pkg/services/ngalert/api/response_actions_test.go`.
- [ ] T008 [P] [US1] Cover HA episode uniqueness, stale slots, recovering instances, resolve eligibility, retries, quota contention and worker recovery on the SQL matrix in `pkg/services/ngalert/store/response_actions_integration_test.go`.
- [ ] T009 [P] [US1] Cover typed inputs, rendering failures, destination enforcement, secret redaction and scoped operations against controlled services in `pkg/services/ngalert/responseactions/execution_test.go`.
- [ ] T010 [P] [US1] Cover legacy and App SDK round-trips, file provisioning, credential-free export, older rules and write gating in `pkg/services/ngalert/api/response_action_provisioning_test.go`.
- [ ] T011 [P] [US1] Cover library forms, test outcomes, rule bindings and Viewer/Editor launch behavior using RTL/MSW in `public/app/features/alerting/unified/response-actions/ActionWorkflows.test.tsx`.

### Implementation

- [ ] T012 [P] [US1] Implement revisioned library CRUD, org isolation, secret-reference retention and set/retain/clear semantics in `pkg/services/ngalert/store/response_actions.go` and `pkg/services/ngalert/responseactions/library.go`. Apply `data-model.md` definitions for `Action.Org`, `Action.stable UID`, `Action.revision`, `Action.name`, `Action.description`, `Action.type`, `Action.input schema`, `Action.operation settings`, `Action.approval policy`, `Action.timestamps`, `Secure header.Action UID and revision`, `Secure header.normalized header name`, `Secure header.encrypted value reference` and `Secure header.authorized origin scope`.
- [ ] T013 [P] [US1] Implement strict template and typed input validation, overrides and alert context in `pkg/services/ngalert/responseactions/validation.go`. Apply `data-model.md` definitions for `Action.input schema` (key, type, required flag and optional typed default) and `Action.operation settings` (HTTP method, URL/header/body templates, accepted status set, timeout, Grafana operation enum and typed templated arguments).
- [ ] T014 [P] [US1] Round-trip attachments through `pkg/services/ngalert/models/alert_rule.go`, `pkg/services/ngalert/store/rules/alert_rule.go`, and `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue`, `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue` and `apps/alerting/rules/pkg/app/convert/convert.go`, then regenerate schemas. Preserve rule copies and versions and gate writes until all writers support the field. Apply `data-model.md` definitions for `Rule attachment.Stable UID`, `Rule attachment.action UID`, `Rule attachment.typed input bindings`, `Rule attachment.Automatic/Manual mode` and `Rule attachment.independent resolve boolean`.
- [ ] T015 [P] [US1] Implement immutable run creation, sanitized contextual failures and transactional episode arbitration in `pkg/services/ngalert/store/response_action_runs.go`. Apply `data-model.md` definitions for `Instance cursor and episode.Org`, `Instance cursor and episode.rule UID`, `Instance cursor and episode.stable instance key`, `Instance cursor and episode.last committed scheduled slot`, `Instance cursor and episode.effective firing state`, `Instance cursor and episode.episode ID`, `Run.UID`, `Run.action UID/revision and immutable snapshot`, `Run.rule UID and last folder`, `Run.instance key and sanitized evaluation context`, `Run.optional attachment and episode IDs`, `Run.trigger and source`, `Run.optional requester`, `Run.input snapshot`, `Run.quorum`, `Run.deadline`, `Run.state`, `Run.timestamps` and `Run.final result`. Use Pending approval for guarded runs from the start.
- [ ] T016 [P] [US1] Implement fenced claims, rolling quota reservation, durable dispatch intent and attempt transitions in `pkg/services/ngalert/store/response_action_attempts.go`. Apply `data-model.md` definitions for `Attempt.Run UID and ordinal`, `Attempt.lease generation`, `Attempt.dispatch intent and timing`, `Attempt.result classification` and `Attempt.sanitized request and response`, including indexed org reservation time.
- [ ] T017 [P] [US1] Generate typed clients from T003 in `packages/grafana-api-clients/src/clients/rtkq/response-actions/v1/endpoints.gen.ts` and add scoped invalidation and polling in `public/app/features/alerting/unified/api/responseActionsApi.ts`.
- [ ] T018 [US1] [US1] Implement HTTP proxy/TLS reuse, effective destination and redirect policy, credential scoping and sanitized evidence capture in `pkg/services/ngalert/responseactions/http.go` after T012–T013.
- [ ] T019 [P] [US1] Implement typed silence, annotation and pause adapters and the allowlisted operation registry using an org identity and caller/resource permission intersection in `pkg/services/ngalert/responseactions/operations.go` after T013.
- [ ] T020 [P] [US1] Implement shared validated enqueue for test, manual and automatic triggers in `pkg/services/ngalert/responseactions/service.go` after T012–T015. Bind sample tests to a readable rule and check attachment, instance and privileges on each launch.
- [ ] T021 [P] [US1] Implement fenced worker dispatch, eligibility rechecks, backoff, stable destination idempotency and uncertain-outcome recovery in `pkg/services/ngalert/responseactions/worker.go` after T016 and T018–T019.
- [ ] T022 [P] [US1] Wire canonical committed evaluation observations into `pkg/services/ngalert/schedule/schedule.go`, `pkg/services/ngalert/ngalert.go` and `pkg/services/ngalert/evaluation_runner.go` after T020. Ignore synthetic lifecycle events and keep recovery in the current episode.
- [ ] T023 [P] [US1] Round-trip and validate org-local attachments through legacy rule APIs, exports and file provisioning in `pkg/services/ngalert/api/api_provisioning.go`, `pkg/services/ngalert/api/api_ruler_export.go` and `pkg/services/provisioning/alerting/rules_types.go` and `pkg/services/provisioning/alerting/rules_provisioner.go` after T014 and T020.
- [ ] T024 [P] [US1] Register authenticated action CRUD, test, manual launch and scoped run detail for test results in `pkg/services/ngalert/api/response_actions.go` and `pkg/services/ngalert/api/api.go` after T020. Enforce revision preconditions and feature-disabled behavior.
- [ ] T025 [P] [US1] Add the org library, typed editor, secure-header controls and sample/real test results, and register library and authenticated launch routes in `public/app/features/alerting/routes.tsx`. Implement the screen in `public/app/features/alerting/unified/response-actions/ActionLibrary.tsx` after T017.
- [ ] T026 [P] [US1] Integrate attachment bindings and mode/resolve controls in `public/app/features/alerting/unified/rule-editor/RuleEditor.tsx` after T014 and T017.
- [ ] T027 [P] [US1] Integrate contextual launch confirmation with input overrides in `public/app/features/alerting/unified/response-actions/LaunchAction.tsx`, `public/app/features/alerting/unified/triage/rows/InstanceRow.tsx` and `public/app/features/alerting/unified/triage/instance-details/InstanceDetailsDrawer.tsx` after T017.
- [ ] T028 [US1] Wire the service and worker lifecycle in `pkg/server/wire.go` and regenerate Wire after T021–T024. Verify flag-off startup and behavior.

## Phase 4 — US2 Approve a production change (P1)

**Goal** Eligible people can approve or reject a guarded run and follow its result.

**Independent test** Exercise quorums one through three, including concurrent decisions on different replicas. Verify zero dispatch before quorum, self-vote denial, duplicate feedback after transition, one logical execution after quorum, and zero executions on rejection or expiry.

### Tests

- [ ] T029 [P] [US2] Cover decision API authorization, duplicate response text and refreshed run state in `pkg/services/ngalert/api/response_action_decisions_test.go`.
- [ ] T030 [P] [US2] Cover quorum, concurrent approval/rejection/expiry, requester exclusion and terminal duplicate recognition on the SQL matrix in `pkg/services/ngalert/store/response_action_decisions_integration_test.go`.
- [ ] T031 [P] [US2] Cover approval, rejection, sign-in and run status refresh with RTL/MSW in `public/app/features/alerting/unified/response-actions/RunApproval.test.tsx`.

### Implementation

- [ ] T032 [US2] Implement transactional vote counting, rejection and deadline sweeps in `pkg/services/ngalert/store/response_action_decisions.go`. Apply `data-model.md` definitions for `Decision.Run UID`, `Decision.stable human user ID`, `Decision.approve/reject`, `Decision.timestamp`, `Decision.source`, `Run.quorum`, `Run.deadline` and `Run.state`.
- [ ] T033 [US2] Connect expiry to the worker lifecycle in `pkg/services/ngalert/responseactions/worker.go` and expose decision submission in `pkg/services/ngalert/api/response_action_decisions.go` after T032. Recheck eligible human and rule-read authorization and reuse the run projection.
- [ ] T034 [P] [US2] Add quorum configuration to `public/app/features/alerting/unified/response-actions/ActionLibrary.tsx` after T025 and T017.
- [ ] T035 [P] [US2] Add authenticated decision confirmation, status polling and run result in `public/app/features/alerting/unified/response-actions/RunApproval.tsx` after T017. Register the authenticated decision route in `public/app/features/alerting/routes.tsx` after T025. Support preselected link decisions and submission-time denials.

## Phase 5 — US3 Acknowledge or silence from a notification (P1)

**Goal** Notification recipients can confirm routine responses without an account. Run and decision links use authenticated confirmations.

**Independent test** Deliver grouped alerts through Slack bot, Slack webhook, Teams, HTML email and JSON webhook. Open links with no mutation, confirm a default silence twice with one effect, confirm an eight-hour region silence and find an acknowledgement on the timeline. Verify invalid links cause zero effects and Run/decision links require sign-in and authorization.

### Tests

- [ ] T036 [P] [US3] Test protected GET/POST confirmation, policy revocation, scope, expiry and replay in `pkg/services/ngalert/api/response_confirmation_test.go`.
- [ ] T037 [P] [US3] Test grouped delivery, approval notices, custom helper options and inert previews in `pkg/services/ngalert/notifier/response_links_test.go`.
- [ ] T038 [P] [US3] Test concurrent claims and interrupted silence/acknowledgement reconciliation in `pkg/services/ngalert/store/response_capabilities_integration_test.go`.

### Implementation

- [ ] T039 [P] [US3] Implement scoped capability issue, org generation updates and durable claim/reconciliation in `pkg/services/ngalert/store/response_capabilities.go`. Apply `data-model.md` definitions for `Response capability.Random ID with protected verifier`, `Response capability.operation`, `Response capability.org`, `Response capability.rule`, `Response capability.instance`, `Response capability.matcher/duration/comment parameters`, `Response capability.expiry`, `Response capability.policy generations`, `Response capability.effect ID`, `Response capability.consumption status`, `Acknowledgement.Org/rule/instance`, `Acknowledgement.stable effect ID`, `Acknowledgement.confirmation time` and `Acknowledgement.actor provenance`.
- [ ] T040 [P] [US3] Persist idempotent silence effect identity through `pkg/services/ngalert/notifier/silence_svc.go` and its storage path. Verify interrupted confirmations can find the original effect.
- [ ] T041 [US3] Implement the account-free confirmation and org-admin settings contract in `pkg/services/ngalert/api/response_confirmation.go` and `pkg/services/ngalert/api/response_action_settings.go` after T039–T040. Apply escaping, form protection, safe cache/referrer/log behavior and current policy checks.
- [ ] T042 [P] [US3] Coordinate compatible renderer and template hooks with the pinned Grafana alerting library and update `go.mod` and `go.sum` when compatible upstream support is available. Exercise named links across all contract integrations.
- [ ] T043 [US3] Enrich eligible per-alert delivery, custom responseLink options and inert previews in `pkg/services/ngalert/notifier/alertmanager.go` and `pkg/services/ngalert/notifier/templates.go` after T039 and T042. Route Run links to the authenticated launch and approval notices to configured eligible Slack/Teams recipients, with thread updates where supported.
- [ ] T044 [P] [US3] Integrate an authorized acknowledgement overlay into `pkg/services/ngalert/api/api_ruler_history.go` and `public/app/features/alerting/unified/triage/instance-details/InstanceTimeline.tsx` after T039. Show link-confirmed provenance across historian backends.

## Phase 6 — US4 Inspect and share run results (P2)

**Goal** Viewers see consistent rule-scoped history and action authors can diagnose failures and copy a sanitized request.

**Independent test** Return a controlled error with a long body and a reflected credential. Compare the same run as Viewer and Editor across instance, rule and org history, verify the preview size and sanitized curl, and check cross-org denial, stale launch denial and retained history.

### Tests

- [ ] T045 [P] [US4] Cover list/detail/curl contract, pre-pagination authorization, deleted-rule fallback, quota evidence, sanitization and preview limits in `pkg/services/ngalert/api/response_action_history_test.go`.
- [ ] T046 [P] [US4] Cover history consistency, filters, sanitized copy and Viewer controls in `public/app/features/alerting/unified/response-actions/RunHistory.test.tsx`.

### Implementation

- [ ] T047 [US4] Implement the shared run projection, server-side filters, opaque cursor and authorization before page construction in `pkg/services/ngalert/store/response_action_history.go` and `pkg/services/ngalert/api/response_action_history.go`. Move US1 detail onto that projection, expose shell-quoted curl and apply `data-model.md` definitions for `Run.rule UID and last folder` and `Attempt.sanitized request and response`.
- [ ] T048 [P] [US4] Implement retention cleanup for terminal evidence and obsolete secret references in `pkg/services/ngalert/store/response_action_retention.go` and `pkg/services/ngalert/responseactions/retention.go`, preserving cursor watermarks and active references.
- [ ] T049 [US4] Add the filtered org Runs page, rule Runs tab and instance timeline links to shared detail in `public/app/features/alerting/unified/response-actions/RunHistory.tsx`, `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx` and `public/app/features/alerting/unified/triage/instance-details/InstanceTimeline.tsx` after T047 and T044. Register the Runs route in `public/app/features/alerting/routes.tsx`. Reuse the same detail for approval status, evidence and sanitized curl.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T050 [P] Add bounded metrics, structured summaries and usage reporting in `pkg/services/ngalert/responseactions/metrics.go` and `pkg/services/ngalert/metrics/response_actions.go`. Use the supplied registerer, keep identifiers in logs and follow `contribute/backend/instrumentation.md`.
- [ ] T051 [P] Document setup, permissions, approval, debugging, secret handling and authorized AWX, Rundeck, Jenkins, GitHub and Kubernetes examples in `docs/sources/alerting/configure-alert-response-actions.md`.
- [ ] T052 [P] Coordinate provider library CRUD and attachment round-trip acceptance with the Grafana provider release. Record compatible versions and apply/refresh/no-drift results in `specs/001-alert-response-actions/quickstart.md`, including secure Terraform state handling.
- [ ] T053 [P] Exercise the delivered workflows through the alerting E2E suite in `e2e-playwright/alerting-suite/alert-response-actions.spec.ts`, covering launch, decisions, anonymous response and Viewer history.
- [ ] T054 Regenerate final Wire, API clients, toggles and i18n outputs from `pkg/server/wire.go`, `pkg/services/ngalert/api/response_actions.openapi.yaml`, `pkg/services/featuremgmt/registry.go` and `public/app/features/alerting/unified/response-actions/ActionLibrary.tsx`. Verify backend contract delivery before frontend enablement.
- [ ] T055 Run the targeted test suites, SQL matrix, accessibility and representative usability scenarios in `specs/001-alert-response-actions/quickstart.md`. Record first-attempt results against SC-001–005 and verify flag-off behavior before preview. Coordinate the default-on change in `pkg/services/featuremgmt/registry.go` with GA 13.5 rollout validation.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → final validation. US2 uses US1 run creation, worker and detail. US3 uses US1 manual launch and US2 approval destinations. US4 uses US1 evidence and US2 decisions and integrates the US3 acknowledgement overlay when it joins the timeline. The US4 store projection and retention can start once the US1 evidence schema is stable. Each story has its own acceptance check. Parallel tests in each story can be authored together before the corresponding implementation.

### Parallel examples by story

- **US1** Work on T019 operation adapters, T020 enqueue and T021 worker as their prerequisites land, with T025 library and T026 editor work following the relevant generated client/schema.
- **US2** Author T029–T031 together. Work on T034 quorum settings and T035 decision UI alongside the backend T032–T033 sequence.
- **US3** Implement T039 capability storage, T040 silence identity and T042 renderer dependency work independently. Join confirmation and delivery once their prerequisites land.
- **US4** Author T045 and T046 together. Implement T048 retention alongside T047 history projection, then integrate T049 UI.

## Implementation strategy

Deliver US1 as the first independently verifiable increment. Keep guarded requests pending until the US2 decision path is delivered. Add US2 approvals, US3 notification responses and US4 history, exercising each independent check before expanding enablement. Use separate backend and frontend PRs. Keep preview disabled by default and gate attachment writes on round-trip support from every writer.
