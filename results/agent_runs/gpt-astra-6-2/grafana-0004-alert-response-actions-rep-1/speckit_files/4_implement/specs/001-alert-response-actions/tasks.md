---
description: "Implementation tasks for Alert Response Actions"
---

# Tasks: Alert Response Actions

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for integration choices, and [the API contract](contracts/response-actions.md) for routes, grants and payloads. Paths are repository-relative. Within each story write the indicated tests first and verify the missing behavior before implementing it. Backend and frontend changes have separate reviews.

## Phase 1 — Setup

- [X] T001 Register the disabled preview toggle in the feature registry used by `pkg/services/featuremgmt/toggles_gen.go` and run `make gen-feature-toggles`. Load the enabled, retention and org budget defaults from `conf/defaults.ini` in `pkg/setting/setting_unified_alerting.go` and test the combined availability gates.

## Phase 2 — Foundation

- [X] T002 [P] Register additive migrations in `pkg/services/sqlstore/migrations/ualert/response_actions.go` for the nine record groups in [data-model.md](data-model.md), including rule versions, immutable snapshots, org-scoped uniqueness, due-work and filtered history indexes. Exercise upgrade with pre-feature data on SQLite, PostgreSQL and MySQL.
- [X] T003 [P] Register the three fixed roles and default grants from the contract in `pkg/services/ngalert/accesscontrol/response_actions.go`. Provide current org, folder, rule and operation permission checks for explicit user/team grants and test cross-org and moved-folder cases.
- [X] T004 Wire a shared response-actions service into `pkg/services/ngalert/ngalert.go` and `pkg/services/ngalert/responseactions/service.go` with transactional store, clock, secrets and cancellation. Apply both availability gates to admission and dispatch, continue expiry and retention on disable, and regenerate Wire if affected.

## Phase 3 — US1 · Restart the worker that fired the alert (P1, MVP)

**Goal** An author can test a reusable operation and attach it to the correct worker across firing episodes.

**Independent test** Test with sample and recent instance context, then fire two workers twice on three replicas. Verify returned job ID, four distinct healthy launches with the right targets, and one additional run for an opted-in recovery.

- [X] T005 [P] [US1] Cover CRUD, test API, protected-field edits, input errors and scoped real/sample test responses in `pkg/services/ngalert/api/api_response_actions_test.go`. Verify an invalid binding leaves the recorder untouched.
- [X] T006 [P] [US1] Add SQL matrix and deterministic worker tests in `pkg/services/ngalert/responseactions/execution_test.go` for repeated/stale ticks, recovery, crash boundaries, delayed retries, per-org caps across workers, redirect checks and revocation before dispatch.
- [X] T007 [P] [US1] Cover both rule API representations, older partial updates, explicit detach and export/import in `pkg/services/ngalert/api/api_ruler_test.go` and App SDK conversion tests. Cover library test and attachment journeys with RTL/MSW in `public/app/features/alerting/unified/ResponseActions.test.tsx`.
- [X] T008 [US1] Implement revisioned library CRUD, contact-point-grade encrypted retain/replace/clear headers, action authority validation and attached-delete conflicts in `pkg/services/ngalert/responseactions/library.go`. Apply [data-model.md](data-model.md) fields `Action revision.Org`, `Action revision.UID`, `Action revision.version`, `Action revision.name`, `Action revision.description`, `Action revision.type`, `Action revision.settings`, `Action revision.input schema`, `Action revision.secure header references`, `Action revision.approval count`, `Action revision.eligible user/team IDs`, `Action revision.creator/updater`, `Action revision.timestamps`.
- [X] T009 [US1] Add ordered attachments to internal rule and version storage, `apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue`, `pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`, `pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go` and their read/write adapters. Preserve omitted fields on update, detach on explicit empty, check folder edit and regenerate affected schemas. Apply [data-model.md](data-model.md) fields `Rule attachment.ordered collection`, `Rule attachment.Action UID`, `Rule attachment.input bindings`, `Rule attachment.mode`, `Rule attachment.runOnResolve`.
- [X] T010 [US1] Implement versioned action file provisioning, secure references, provenance, export and definition-before-attachment reconciliation in `pkg/services/provisioning/alerting/provisioner.go` and `pkg/services/provisioning/alerting/rules_types.go`. Add round-trip fixtures alongside existing provisioning testdata.
- [X] T011 [US1] Resolve typed defaults and templates against the full notification context, validate the rendered operation and freeze it at admission in `pkg/services/ngalert/responseactions/admission.go`. Save protected requests as pending and others as approved. Apply [data-model.md](data-model.md) fields `Run.UID`, `Run.org`, `Run.action revision`, `Run.display name`, `Run.folder`, `Run.rule UID/title`, `Run.instance labels`, `Run.episode`, `Run.firing/recovery phase`, `Run.trigger`, `Run.requester`, `Run.test flag`, `Run.frozen context/inputs and policy`, `Run.state/version`, `Run.deadline`, `Run.queued/started/finished times`, `Run.duration`, `Run.sanitized error`.
- [X] T012 [US1] Feed durable observations from live `pkg/services/ngalert/schedule/alert_rule.go` into `pkg/services/ngalert/responseactions/episodes.go` before notification filtering. Reconcile unchanged firing, Recovering and Normal with transactional cursor advancement and unique admission for automatic firings and opted-in recovery in either mode. Keep backtesting side-effect free. Apply [data-model.md](data-model.md) fields `Instance cursor.Org`, `Instance cursor.rule UID`, `Instance cursor.canonical identifying label set`, `Instance cursor.latest evaluation tick`, `Instance cursor.open/closed flag`, `Instance cursor.episode`.
- [X] T013 [US1] Implement HTTP rendering and dispatch in `pkg/services/ngalert/responseactions/http.go` with per-hop destination validation, cross-origin credential removal, notification proxy/TLS, timeout across redirects and accepted-status handling. Produce the shared sanitized exchange, redact secrets and echoes before truncating the preview and suppress uncertain content.
- [X] T014 [US1] Implement Create silence, Add annotation, Pause rule and scoped Grafana API request in `pkg/services/ngalert/responseactions/grafana.go`, using race-safe first-use identity creation, internal propagation and authorized method, resource and org checks. Apply [data-model.md](data-model.md) field `Org settings and identity.stable service-account ID`.
- [X] T015 [US1] Implement replica-safe due claims, rolling reservations (including tests and retries), pre-dispatch gate and authority checks, intent persistence and atomic attempt completion in `pkg/services/ngalert/responseactions/worker.go`. Reclaim unsent work, expose ambiguous outcomes, send stable run ID and apply the model's bounded automatic retry schedule. Apply [data-model.md](data-model.md) fields `Attempt.Run`, `Attempt.ordinal`, `Attempt.unique claim`, `Attempt.lease`, `Attempt.next due time`, `Attempt.dispatch marker`, `Attempt.timings`, `Attempt.sanitized request/response`, `Attempt.truncation`, `Attempt.outcome flags` and `Admission budget.per-org attempt reservations`, `Admission budget.time`, `Admission budget.run/attempt key`.
- [X] T016 [US1] Register contract library and test routes in `pkg/services/ngalert/api/api_response_actions.go` and `pkg/services/ngalert/api/api.go`. Enforce revision and folder checks, select writable sample folder or authorized real instance, return test run UID and expose its folder-scoped sanitized result. Generate Swagger and client types.
- [X] T017 [US1] Add gated library navigation, CRUD and sample/instance test form with returned status, headers and body in `public/app/features/alerting/unified/ResponseActions.tsx` using `public/app/features/alerting/unified/api/responseActionsApi.ts`. Add ordered action selection, typed bindings, mode and recovery controls to `public/app/features/alerting/unified/rule-editor/ResponseActionFields.tsx` and connect to rule load/save, preserving prior attachments.

## Phase 4 — US2 · Respond from the notification (P1)

**Goal** A chat-only responder can act on one identified instance.

**Independent test** Preview all default links on a grouped notification without mutations, then confirm anonymously. Verify the acknowledged instance, each silence duration, custom regional matchers and thread feedback.

- [X] T018 [P] [US2] Test issuance, inert GET/preview, repeated confirmation, altered parameters, disabled buttons, deleted rules and per-alert links on all required transports in `pkg/services/ngalert/notifier/response_links_test.go` and `pkg/services/ngalert/api/api_response_links_test.go`.
- [X] T019 [P] [US2] Cover mobile anonymous confirmation, timeline attribution and admin settings with RTL/MSW in `public/app/features/alerting/unified/ResponseConfirmation.test.tsx`.
- [X] T020 [US2] Implement immutable per-alert issuance, verifier storage, idempotent confirmation receipts, default/custom scopes, duration and acknowledgement timeline records in `pkg/services/ngalert/responseactions/links.go`. Apply [data-model.md](data-model.md) fields `Link and acknowledgement.opaque authenticated link reference`, `Link and acknowledgement.org`, `Link and acknowledgement.rule`, `Link and acknowledgement.instance`, `Link and acknowledgement.operation`, `Link and acknowledgement.complete normalized parameters`, `Link and acknowledgement.optional attachment/revision or run`, `Link and acknowledgement.server-held chat delivery reference`, `Link and acknowledgement.verifier`, `Link and acknowledgement.actor kind/ID`, `Link and acknowledgement.source`, `Link and acknowledgement.time` and `Org settings and identity.Buttons enabled`.
- [X] T021 [US2] Register read-only public confirmation GET, same-origin-protected POST and admin GET/PUT settings in `pkg/services/ngalert/api/api_response_links.go`. Recheck integrity, rule and settings at confirmation, create silences with org identity, retain verified actor or holder attribution, and protect tokens in logs and referrers. Route Run/vote to authenticated confirmation.
- [X] T022 [US2] Extend the external grafana/alerting receiver/template module with an optional per-alert provider, then pin it in `go.mod`. Supply it from GrafanaAlertmanagerOpts and `pkg/services/ngalert/notifier/templates.go` for live responseLink and inert sample previews. Render instance-labelled controls in both Slack transports, Teams cards and `emails/templates/ng_alert_notification.mjml` (regenerate HTML), plus contract responseLinks keys per webhook alert. Reply via server-held thread references where supported.
- [X] T023 [US2] Mount the mobile confirmation screen in `public/app/features/alerting/unified/ResponseConfirmation.tsx`, show bound operation and outcome, add admin button controls to `public/app/features/alerting/unified/Settings.tsx` and surface acknowledgement actor/time in the instance timeline.

## Phase 5 — US3 · Approve a production rollback (P1)

**Goal** An authorized responder requests a manual action and independent reviewers decide whether it runs.

**Independent test** Request from Slack after login. Exercise quorums one to three, duplicate votes across clients, requester and Viewer denial, concurrent final votes, rejection and two-hour expiry. Only a completed quorum launches one job.

- [X] T024 [P] [US3] Test decision and manual-run contracts, quorum races and expiry on shared SQL, changed membership, duplicate approvals after dispatch and protected tests in `pkg/services/ngalert/responseactions/decisions_test.go` and `pkg/services/ngalert/api/api_response_decisions_test.go`.
- [X] T025 [P] [US3] Test permitted Run buttons, login return, pending status, duplicate decision and terminal feedback in `public/app/features/alerting/unified/ApprovalProgress.test.tsx` using RTL/MSW.
- [X] T026 [US3] Implement manual and confirmed-link run admission in `pkg/services/ngalert/api/api_response_runs.go` using current folder execution rights, server-resolved rule/instance/attachment, typed inputs, requester-scoped idempotency and frozen policy. Preserve the link trigger and authenticated requester.
- [X] T027 [US3] Implement transactional votes, decision endpoint, duplicate approval response, quorum release and periodic expiry in `pkg/services/ngalert/responseactions/decisions.go` and `pkg/services/ngalert/api/api_response_decisions.go`. Serialize with deadline and rejection, check current eligibility and exclude requester. Apply [data-model.md](data-model.md) fields `Vote.Org`, `Vote.run`, `Vote.stable Grafana user ID`, `Vote.decision`, `Vote.source`, `Vote.timestamp`.
- [X] T028 [US3] Notify configured eligible reviewers after pending admission, including tests, from `pkg/services/ngalert/notifier/response_approvals.go`. Send authenticated Slack/Teams Approve and Reject choices bound to the run, resume confirmation after login and publish the decision/result where supported.
- [X] T029 [US3] Connect manual Run on alert list and instance view, policy editing in the library, authenticated confirmation and run-page progress in `public/app/features/alerting/unified/ApprovalProgress.tsx` and `public/app/features/alerting/unified/ResponseActions.tsx`. Show count, deadline, current decision, duplicate message and terminal result.

## Phase 6 — US4 · Diagnose a failed job together (P2)

**Goal** A folder reader sees the same diagnostic evidence from each history entry point.

**Independent test** Return 400 with an empty optional target and an echoed secure header. As a Viewer inspect the same run from timeline, rule and library, then copy curl. Check requester, target, error, credential substitution and denial for an unrelated reader.

- [X] T030 [P] [US4] Test list, detail, export and curl projection with moved/deleted rules, sample folders, guessed UIDs, secret echoes across truncation boundaries and shell quoting in `pkg/services/ngalert/api/api_response_history_test.go`.
- [X] T031 [P] [US4] Cover all three entrances, filters, rule-detail-only last status, unknown outcomes and Copy as curl using RTL/MSW in `public/app/features/alerting/unified/RunDetail.test.tsx`.
- [X] T032 [US4] Implement contract run queries, export and curl projection in `pkg/services/ngalert/responseactions/history.go` and `pkg/services/ngalert/api/api_response_history.go`. Apply current or recorded folder ACL per contract before pagination, totals or export. Reuse sanitized exchanges for every view and quote literals safely around explicit local credential substitutions.
- [X] T033 [US4] Build shared run detail in `public/app/features/alerting/unified/RunDetail.tsx`, integrate instance timeline, Runs tab in `public/app/features/alerting/unified/RuleViewer.tsx` and filtered library Runs in `public/app/features/alerting/unified/ResponseActions.tsx`. Show snapshot, requester, timing, votes, attempts, errors, response preview, test and uncertain-outcome indicators, curl and rule-detail last status.

## Phase 7 — Polish and cross-cutting concerns

- [X] T034 [P] Implement retention cleanup in `pkg/services/ngalert/responseactions/retention.go` and test terminal-only pruning across restarts while preserving active snapshots, episode high-water marks and live response capabilities.
- [X] T035 [P] Register bounded metrics per registry in `pkg/services/ngalert/metrics/response_actions.go` per `contribute/backend/instrumentation.md`. Emit one sanitized terminal summary per run and integrate usage counts by action type, attachment mode and interval link-run share (including zero denominator). Verify counts against completed runs.
- [ ] T036 [P] Publish configuration, provisioning and AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes in `docs/sources/alerting/response-actions/_index.md`. Supply companion provider acceptance fixtures in `pkg/services/provisioning/alerting/testdata/response_actions.yaml` covering the 13.3 resource and rule-group block, and coordinate round-trip validation with provider maintainers.
- [ ] T037 Execute `specs/001-alert-response-actions/quickstart.md` end to end, including SQL matrix, frontend suites, three-node acceptance, mixed-version rule updates and disable/retention behavior. Validate generated Swagger/client, rule schemas, Wire and translated UI strings. Enable only after all rule writers preserve attachments.
- [X] T038 Track preview and GA acceptance against `specs/001-alert-response-actions/plan.md`: 13.3 preview off by default March 24, 2027, Cloud April 7, four unaided partner exercises with at least three successes, preset-gallery review and 13.5 default-on target June 16. Keep the instance setting enabled by default.

## Dependencies and parallel execution

Setup → Foundation → US1. US2 uses US1's identity, attachments and operation dispatch. US3 uses US1 admission and US2 authenticated confirmation links. US4 can start after US1 exposes runs and sanitized exchanges, using decision fixtures until US3 lands. Integrate the shared library screen sequentially. All stories → final acceptance.

| Story | Parallel example |
|---|---|
| US1 | T005 API, T006 execution and T007 compatibility/UI tests use separate files. |
| US2 | T018 transport/API and T019 browser confirmation tests can proceed together. |
| US3 | T024 decision semantics and T025 browser progress tests can proceed together. |
| US4 | T030 history API and T031 navigation tests can proceed together. |

## Implementation strategy

Deliver Phases 1–3 behind the preview flag as the restart MVP. Demonstrate its healthy-destination and failure cases before enabling notification responses. Deliver US2, then the approval workflow in US3. Validate US4 separately with a seeded failed run. Land additive backend contracts ahead of their frontend consumers. The receiver dependency must be available before T022 integration, and the Terraform provider release is an external milestone.
