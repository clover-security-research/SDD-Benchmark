---
description: "Implementation tasks for Alert Response Actions"
---

# Tasks — Alert Response Actions

**Input** [Feature specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** `- [ ] TNNN [P?] [USn?] Description with repository-relative file paths`. [P] identifies work that can proceed alongside other explicitly identified tasks once their prerequisites are complete.

**Path conventions** Paths for new files are proposed implementation locations. Field references in the checklist use the field labels from the data model table. Backend and frontend are separate PRs. The frontend consumes the published API contract through generated clients.

## Phase 1 — Setup

- [X] T001 [P] Register the disabled-by-default `alertingResponseActions` preview flag in `pkg/services/featuremgmt/toggles.go` and regenerate server and frontend toggle artifacts (FR-021).
- [X] T002 [P] Add response action retention, outbound attempt limit and destination policy configuration in `conf/defaults.ini` and `pkg/setting/setting_response_actions.go`, reusing notification webhook networking settings as specified in `specs/001-alert-response-actions/research.md` (FR-002, FR-020, FR-021).

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Define shared action, attachment, run and attempt types and portable additive migrations in `pkg/services/ngalert/responseactions/model.go` and `pkg/services/sqlstore/migrations/ualert/response_actions.go`. Implement the shared constraints from [data-model.md](data-model.md) for `Action.Org`, `Action.UID`, `Action.name`, `Action.description`, `Action.revision`, `Action.provenance`, `Action.typed input definitions`, `Action.HTTP or Grafana operation`, and `Action.optional approval policy`.
- [X] T004 [P] Register fixed library read/write and approval roles and a manual run grant in `pkg/services/ngalert/accesscontrol/roles.go` and compose them with org and folder authorization in `pkg/services/ngalert/api/authorization.go`, including the default grants and user/team grants in FR-020.
- [X] T005 Implement admission, snapshot lifecycle and transactional run/attempt claims in `pkg/services/ngalert/responseactions/run_store.go` using the [data-model.md](data-model.md) transitions and fields `Run.Org`, `Run.action UID and revision`, `Run.rule and folder context`, `Run.instance snapshot`, `Run.episode and direction when applicable`, `Run.requester`, `Run.trigger`, `Run.status`, `Run.timestamps`, `Run.sanitized request/response/error`, `Run.approval policy snapshot`, `Attempt.Run UID`, `Attempt.ordinal`, `Attempt.claim and deadline`, `Attempt.timestamps`, `Attempt.redacted initial request and final destination`, `Attempt.response status/headers/body`, `Attempt.failure classification` and `Attempt.retry due time`. Implement `Org preference and attempt ledger.outbound permit timestamps` from the same file, including transactional rolling admission and pruning. Persist pending runs at admission and give the worker a claim boundary that admits only executable work.
- [X] T006 Register flag-gated response action API routing and bind worker startup/shutdown to ngalert's lifecycle in `pkg/services/ngalert/api/api.go` and `pkg/services/ngalert/ngalert.go`. Use bounded polling, UTC database time, deadline recovery and indeterminate failure without replay of an abandoned dispatch. Regenerate Wire if service initialization changes.

## Phase 3 — US1 Run remediation from a firing alert (P1, MVP)

**Goal** Author, test and attach actions and dispatch one firing run per instance episode, with independent resolve runs.

**Independent test** Test a templated action with both sample and real alert data against a controlled destination. Fire twice across three replicas, verify one run per episode plus distinct instance and resolve runs, then confirm retry attempts stay under their originating run.

- [X] T007 [P] [US1] Add authenticated library/test contract cases in `pkg/tests/api/alerting/response_actions_test.go` for org isolation, grant and folder enforcement, revisions, secure-field updates, referenced deletion and test submissions.
- [X] T008 [P] [US1] Add deterministic SQL matrix and scheduler cases in `pkg/services/ngalert/responseactions/episode_test.go` and `pkg/services/ngalert/schedule/response_actions_test.go` for duplicate and late observations, Recovering, missing series, changed generations, transient SQL failures, restarts, retry classification, rolling attempt limits and ambiguous claims.
- [X] T009 [P] [US1] Add attachment round-trip cases in `pkg/tests/apis/alerting/response_actions_rules_test.go` and `pkg/services/provisioning/alerting/response_actions_test.go` for legacy clients, App SDK clients, group writes, restore and file provisioning.
- [X] T010 [P] [US1] Add scoped executor tests in `pkg/services/ngalert/responseactions/executor_test.go` for template/input failures, redirects and actual dial/proxy policy, deadlines, accepted responses, reflected credential redaction, and Grafana operation authorization after author departure.
- [X] T011 [US1] Implement org-scoped revisioned CRUD, typed inputs, template validation and encrypted secure-value rotation, preservation and removal in `pkg/services/ngalert/responseactions/library.go` and `pkg/services/ngalert/api/api_response_actions.go`. Enforce the referenced-action deletion conflict and provide library and test endpoints per `specs/001-alert-response-actions/contracts/interfaces.md`.
- [X] T012 [P] [US1] Implement the executor and reusable redaction in `pkg/services/ngalert/responseactions/executor.go` and `pkg/services/ngalert/responseactions/redaction.go`. Bind the specified notification template context, enforce rendered and redirected destination policy on the actual network route, and reuse Grafana silence, annotation and pause services with a scoped org execution identity. Authorize custom Grafana method/path and target at dispatch. Implement [data-model.md](data-model.md) fields `HTTP settings.Method`, `HTTP settings.URL template`, `HTTP settings.headers with secure marker`, `HTTP settings.body template`, `HTTP settings.accepted statuses`, `HTTP settings.timeout`, `Grafana settings.Operation`, `Grafana settings.target` and `Grafana settings.operation parameters or custom method/path/body`. Handle response limits and partial reflected secrets at capture, then classify and schedule only observed retryable automatic failures.
- [X] T013 [P] [US1] Persist attachments in current and versioned rules and validate same-org references and merged inputs at write in `pkg/services/ngalert/models/alert_rule.go` and `pkg/services/ngalert/store/rules/models.go`, including the additive rule migration in `pkg/services/sqlstore/migrations/ualert/response_action_attachments.go`. Implement [data-model.md](data-model.md) fields `Attachment.Org/rule UID`, `Attachment.action UID`, `Attachment.typed input overrides`, `Attachment.mode` and `Attachment.onResolve`. Use the shared action model and coordinate rule writes and library deletion transactionally when wiring the entry points in T014.
- [X] T014 [US1] Carry attachment presence and values through legacy Ruler/provisioning updates and exports, App SDK schemas and storage, group writes, and restore in `pkg/services/ngalert/prom/response_actions.go`, `pkg/services/ngalert/api/compat/response_actions.go`, `pkg/registry/apps/alerting/rules/response_actions.go` and `apps/alerting/rules/Makefile` (regenerate supported version schemas and types). Preserve omitted values and clear on explicit empty lists.
- [X] T015 [US1] Implement file provisioning and export in `pkg/services/provisioning/alerting/response_actions.go`, creating org-owned actions before resolving rule group references and preserving provenance through the rule paths established in T014.
- [X] T016 [US1] Implement atomic observation and enqueue in `pkg/services/ngalert/responseactions/episode.go` and hook the live post-evaluation and missing-series resolution paths in `pkg/services/ngalert/schedule/alert_rule.go`. Implement [data-model.md](data-model.md) fields `Instance and episode.Canonical label identity`, `Instance and episode.rule generation`, `Instance and episode.last observation timestamp`, `Instance and episode.active episode ID`, `Instance and episode.state` and `Instance and episode.start/end`. Fence old revisions, exclude preview/backtest/deletion events and enqueue resolve separately for either attachment mode.
- [X] T017 [US1] Wire real-instance and sample test execution and automatic dispatch through shared admission and the executor in `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/responseactions/worker.go`. Require readable rule context, revalidate dispatch permissions and live targets, cancel outstanding work for deleted targets and implement the folder-authorized run detail endpoint for test outcomes and reuse it for later triggers.
- [X] T018 [US1] Publish the authenticated response actions OpenAPI contract and generate alerting clients through `pkg/services/ngalert/api/api_response_actions.go` and `packages/grafana-api-clients/package.json`. Regenerate through the same pipeline as later story endpoints become available.
- [X] T019 [P] [US1] Add MSW behavior tests for library, sample/real test and attachment editing in `public/app/features/alerting/unified/components/response-actions/ActionLibrary.test.tsx` and `public/app/features/alerting/unified/rule-editor/ResponseActionAttachments.test.tsx`.
- [X] T020 [P] [US1] Build library navigation and create/edit/test views with secure field metadata, test status and response using generated clients in `public/app/features/alerting/routes.tsx` and `public/app/features/alerting/unified/components/response-actions/ActionLibrary.tsx`.
- [X] T021 [P] [US1] Add typed attachment controls and round-trip form values for Grafana-managed rules in `public/app/features/alerting/unified/rule-editor/ResponseActionAttachments.tsx`, including default inputs, mode and on-resolve.

## Phase 4 — US2 Respond from a notification (P1)

**Goal** Confirm acknowledgement and silence from notifications and run manual actions with Grafana permissions.

**Independent test** Deliver a grouped alert through each default integration. Preview links with zero changes, confirm ACK and an 8h regional silence signed out, and run the attached manual action from a notification and both Grafana entry points as an Editor.

- [X] T022 [P] [US2] Add confirmation and manual contract cases in `pkg/tests/api/alerting/response_action_links_test.go` for inert GET, protected POST, auth continuation, repeat receipt, tampering, stale rule identity and attachment, subpath URLs, and disable/re-enable revocation.
- [ ] T023 [P] [US2] Add grouped channel, helper and preview cases in `pkg/services/ngalert/notifier/response_links_test.go` for the required default controls, webhook payload, explicit matcher scope, attribution and verified Slack thread feedback.
- [X] T024 [P] [US2] Implement manual admission and instance/input checks under the run grant in `pkg/services/ngalert/api/api_response_actions_runs.go` and `pkg/services/ngalert/responseactions/manual.go` using the shared run entry.
- [X] T025 [P] [US2] Persist handles, confirmation receipts and revocable org preferences in `pkg/services/ngalert/responseactions/link_store.go` and `pkg/services/sqlstore/migrations/ualert/response_action_links.go`. Implement [data-model.md](data-model.md) fields `Response link.Hash of opaque handle`, `Response link.org`, `Response link.link generation`, `Response link.rule identity`, `Response link.canonical labels`, `Response link.operation and validated parameters`, `Response link.action/run reference as applicable`, `Response link.optional verified notification context` and `Org preference and attempt ledger.Org link enabled flag and generation`. Enforce rule lifetime and org generation and keep tokens outside logs and audit payloads.
- [X] T026 [US2] Implement org-admin settings, read-only confirmation GET and protected POST in `pkg/services/ngalert/api/api_response_actions_links.go`. Enforce operation bindings, current eligibility, login return, no caching, no referrer and token-safe logging as specified in `specs/001-alert-response-actions/contracts/interfaces.md`. Implement idempotent silence and ACK receipts in `pkg/services/ngalert/responseactions/confirmation.go` using [data-model.md](data-model.md) fields `Response event.Org`, `Response event.rule`, `Response event.instance identity`, `Response event.operation`, `Response event.actor`, `Response event.time` and `Response event.silence reference and source when applicable`.
- [ ] T027 [US2] Integrate per-alert extension hooks for Slack bot and webhook, Teams and JSON webhook through `pkg/services/ngalert/notifier/alertmanager.go` and coordinate the supporting `github.com/grafana/alerting` pin in `go.mod` and `go.sum`. Add scoped `responseLink` templates with inert previews in `pkg/services/ngalert/notifier/templates.go`, verified Slack thread feedback, and default controls in `emails/templates/ng_alert_notification.mjml` and `public/emails/ng_alert_notification.html`.
- [X] T028 [US2] Add authorized manual action affordances for rule/alert list instances and instance detail, plus org-admin link settings and MSW tests, in `public/app/features/alerting/unified/rule-list/components/AlertRuleListItem.tsx`, `public/app/features/alerting/unified/components/response-actions/ManualRunAction.tsx`, `public/app/features/alerting/unified/components/response-actions/ResponseLinkSettings.tsx` and `public/app/features/alerting/unified/components/response-actions/ManualRunAction.test.tsx`.

## Phase 5 — US3 Review a risky action before execution (P1)

**Goal** Enforce eligible distinct approvals, rejection and expiry consistently for every trigger.

**Independent test** Request quorum two, try self-approval, approve twice as one eligible user and approve once as another. Confirm one execution and visible outcome, then check that rejected and expired requests send nothing.

- [X] T029 [P] [US3] Add decision contract, notice and SQL race tests in `pkg/tests/api/alerting/response_action_approvals_test.go` and `pkg/services/ngalert/responseactions/approval_test.go` for all quorums and triggers, eligibility, exact duplicate acknowledgement after completion, durable notices and controlled-clock expiry.
- [X] T030 [P] [US3] Add MSW tests for policy editing, pending progress and decision outcomes in `public/app/features/alerting/unified/components/response-actions/RunApproval.test.tsx`.
- [X] T031 [US3] Implement decisions, pending expiry and atomic quorum advancement in `pkg/services/ngalert/responseactions/approval.go` and `pkg/services/sqlstore/migrations/ualert/response_action_approvals.go`, using [data-model.md](data-model.md) fields `Approval decision.Run UID`, `Approval decision.actor user UID`, `Approval decision.decision`, `Approval decision.source` and `Approval decision.time`. Recheck eligibility and deadline transactionally, look up counted approvals before terminal-state rejection, and release encrypted revision references on rejection or expiry.
- [X] T032 [US3] Wire action policy validation, the authenticated decisions endpoint and Approve/Reject confirmation into `pkg/services/ngalert/responseactions/library.go`, `pkg/services/ngalert/api/api_response_actions_runs.go` and `pkg/services/ngalert/api/api_response_actions_links.go`. Persist bounded-retry Slack and Teams notices with decision and run URLs in `pkg/services/ngalert/responseactions/approval_notices.go`.
- [X] T033 [US3] Build the approval policy editor and run decision/progress display with current status, permission gates and shared run result URLs in `public/app/features/alerting/unified/components/response-actions/ApprovalPolicyFields.tsx` and `public/app/features/alerting/unified/components/response-actions/RunApproval.tsx`. Register the run detail route and render its outcome in `public/app/features/alerting/routes.tsx` and `public/app/features/alerting/unified/components/response-actions/RunDetail.tsx` before emitting approval notice URLs in the enabled deployment.

## Phase 6 — US4 Inspect and debug a run (P2)

**Goal** Surface the same sanitized results across the three history views and allow safe HTTP reproduction.

**Independent test** Trigger a failure with a reflected secure header and a response over 4 KiB. Compare the three views as a folder-authorized Viewer, verify curl placeholders, and confirm that a Viewer outside the folder cannot list or open the run.

- [X] T034 [P] [US4] Add list/detail contract cases in `pkg/tests/api/alerting/response_action_history_test.go` for filters, mixed-visibility pagination, deleted rule scope, cross-org denial, response truncation and secure field stripping.
- [X] T035 [P] [US4] Add MSW cases for shared run details, retry and decision data, timeline receipts and curl in `public/app/features/alerting/unified/components/response-actions/RunHistory.test.tsx`.
- [X] T036 [US4] Implement a shared run read model with filters, stable bounded cursor pagination after authorization, and redacted detail in `pkg/services/ngalert/responseactions/history.go` and `pkg/services/ngalert/api/api_response_actions_runs.go`. Serialize request and attempt details, original and final destinations and decisions; use current rule folder scope or authorized recorded folder scope for deleted rules.
- [X] T037 [P] [US4] Add batched retention from terminal time and active-work preservation in `pkg/services/ngalert/responseactions/retention.go` and `pkg/services/ngalert/responseactions/retention_test.go`. Preserve episode deduplication and active secret references and clean dependent history records safely.
- [X] T038 [US4] Build the org Runs page with filters and extend the existing run detail with shell-safe Copy as curl with named placeholders in `public/app/features/alerting/unified/components/response-actions/RunHistory.tsx`, `public/app/features/alerting/unified/components/response-actions/RunDetail.tsx` and `public/app/features/alerting/routes.tsx`. Reuse the approval panel and shared run URL.
- [X] T039 [US4] Integrate the same run query and detail in the rule Runs tab and instance timeline, show ACK/silence receipts with attribution, and add last-run status on the rule detail in `public/app/features/alerting/unified/components/response-actions/RuleRuns.tsx` and `public/app/features/alerting/unified/components/response-actions/InstanceResponseTimeline.tsx`.

## Phase 7 — Polish and cross-cutting concerns

- [X] T040 [P] Add bounded Prometheus counters and duration, one sanitized informational terminal summary tied to the logical terminal transition, and usage reporting in `pkg/services/ngalert/metrics/response_actions.go`, `pkg/services/ngalert/responseactions/telemetry.go` and `pkg/infra/usagestats/response_actions.go`. Follow `contribute/backend/instrumentation.md` and verify the exact dimensions and exclusions in FR-023 and the plan.
- [X] T041 [P] Document feature availability, operation permissions, configuration, history, Terraform and AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes in `docs/sources/alerting/response-actions/_index.md`.
- [ ] T042 Verify the feature-off behavior, database matrix, notification module pin and compatible Terraform provider release with library CRUD and group attachment apply/refresh, including sensitive write-only values, using `specs/001-alert-response-actions/quickstart.md`. Run the representative responder and author studies and record SC-001–SC-006 results there. Keep the 13.5 default-on change in its separate release change per `specs/001-alert-response-actions/plan.md`.

## Dependencies and execution order

- Setup (T001–T002) → foundation (T003–T006). T005 needs T003; T006 needs the flag, grants and store.
- Foundation → US1. T012 and T013 use the shared model and can proceed alongside T011. T014 needs T011 and T013 to connect validation and reference checks on rule writes. T014 precedes T015. T016 needs persisted attachments and the shared admission store. T017 integrates CRUD, execution and scheduling. T018 precedes frontend API integration.
- US1 shared library, attachments and admission → US2. T024 and T025 precede T026. T027 uses the confirmation bindings, and T028 uses the manual and settings API contracts.
- US1 admission and US2 confirmation bindings → US3. T031 can start before US2 UI completion; T032 needs decision persistence and the confirmation route. T033 consumes the decision contract.
- US1 run records → US4 read model. Final history integration also consumes US2 timeline receipts and US3 decisions. Coordinate sequential edits to shared routes, API handlers and generated clients. T039 follows T036 and T038.
- All stories → cross-cutting validation. T042 follows telemetry and documentation. Draft story tests from the contracts before their implementation and run each story's independent check when its integration is ready.

## Parallel execution examples

| Story | Tasks that can proceed together |
|---|---|
| US1 | Draft T007–T010 in separate suites. With the foundation available, implement T012 and T013 in parallel. After T018, build the separate library and rule editor surfaces in T020 and T021. |
| US2 | Draft T022 and T023 independently. Build manual admission (T024) alongside link persistence (T025). |
| US3 | Draft backend contract and race coverage (T029) alongside frontend behavior cases (T030). |
| US4 | Draft API and UI cases (T034 and T035) independently. Build authorized reads (T036) alongside retention (T037). |

## Implementation strategy

Deliver US1 first behind the disabled preview flag. Validate the controlled-destination and HA scenarios against actions without an approval policy. Keep approval-gated runs pending until the full approval workflow ships. Add notification/manual entry points, then approval decisions, then complete the shared history views. Keep preview release gated on the coordinated provider and notification dependencies and the acceptance checks in T042.
