---
description: "Implementation checklist for Alert Response Actions"
---

# Tasks — Alert Response Actions

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [management contract](contracts/management-api.md), [link contract](contracts/response-links.md) and [quickstart](quickstart.md).

Paths are repository-relative unless identified as provider-repository paths. Data-model citations use the entity names and camelCase field identifiers for the corresponding fields in the model table and its validation section. Use colocated Go tests with `testing/synctest` for timing-sensitive unit tests, React Testing Library with MSW for UI tests and the supported SQL matrix for HA tests.

## Phase 1 — Setup

- [X] T001 [P] Define `alertingResponseActions` in `pkg/services/featuremgmt/toggles.go`, regenerate the feature registry, and record the preview and GA default transition in `docs/sources/alerting/response-actions.md`.
- [X] T002 [P] Add the instance enable, retention and attempt-limit settings in `conf/defaults.ini` and `pkg/setting/setting.go`.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Register portable run, library, episode, decision, attempt, admission, issuance, acknowledgement, settings and outbox migrations in `pkg/services/sqlstore/migrations/ualert/response_actions.go`, with org-scoped references and worker, expiry and history indexes per `data-model.md`.
- [X] T004 [P] Define library reader, writer and approver fixed roles and rule-scoped run checks in `pkg/services/ngalert/accesscontrol/response_actions.go`; apply the management contract's role defaults, instance visibility and current rule read requirements.
- [X] T005 [P] Add stable rule attachments in `pkg/services/ngalert/models/alert_rule.go` and `apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue`, with `data-model.md` definitions for `Attachment.uid`, `Attachment.actionUid`, `Attachment.inputs`, `Attachment.mode` and `Attachment.runOnResolve`. Regenerate rule types and clients.
- [X] T006 Preserve attachments across versions, conversion, restoration, export, legacy writes and file provisioning in `apps/alerting/rules/pkg/apis/alerting/response_actions.go`, `pkg/services/ngalert/api/tooling/definitions/alert_rules.go` and `pkg/services/provisioning/alerting/response_actions.go`. Preserve omitted fields and honor explicit empty lists, including while disabled.
- [X] T007 Define the shared run lifecycle, snapshot persistence and transactional worker state transitions in `pkg/services/ngalert/responseactions/runs.go` and `pkg/services/ngalert/store/response_action_runs.go`. Follow `data-model.md` for `Run.uid`, `Run.actionUid`, `Run.ruleUid`, `Run.attachmentUid`, `Run.episode`, `Run.instanceFingerprint`, `Run.trigger`, `Run.phase`, `Run.requester`, `Run.snapshot`, `Run.reviewSummary`, `Run.timestamps`, `Run.expiry`, `Run.state`, `Run.duration`, `Run.errorCategory`, `Run.outcome` and historical display labels.
- [X] T008 Implement shared decision and expiry transactions in `pkg/services/ngalert/responseactions/approvals.go` and `pkg/services/ngalert/store/response_action_decisions.go`, following `data-model.md` for `Decision.runUid`, `Decision.actor`, `Decision.decision`, `Decision.source` and `Decision.decidedAt`. Apply current authorization, requester exclusion, distinct cross-channel votes, recorded repeat results and atomic final approval or rejection.
- [X] T009 Wire the service lifecycle and management route registration in `pkg/services/ngalert/ngalert.go` and `pkg/services/ngalert/api/response_actions.go`; establish rollout gating, org context and OpenAPI conventions for all story endpoints.

## Phase 3 — US1 Automate recurring remediation (P1, MVP)

**Goal** Author, test and attach a reusable action with durable automatic execution.

**Independent test** Use sample and real-instance tests, then drive 100 instances through firing, repeated evaluation, resolution and refiring on three replicas. Verify per-instance deduplication, separate opted-in resolution runs and retries within one logical run.

- [X] T010 [P] [US1] Cover library CRUD, secure rotation and sample and real test semantics from the management contract in `pkg/services/ngalert/api/response_action_library_test.go`.
- [X] T011 [P] [US1] Cover portable attachment round trips, three-replica deduplication, resolution in either mode, delayed observations and ambiguous attempt recovery in `pkg/services/ngalert/responseactions/automatic_integration_test.go`.
- [X] T012 [US1] Implement library storage and validation in `pkg/services/ngalert/responseactions/actions.go` and `pkg/services/ngalert/store/response_actions.go`, following `data-model.md` for `Action.uid`, `Action.revision`, `Action.name`, `Action.description`, `Action.type`, `Action.inputSchema`, `Action.settings`, `Action.approvalQuorum`, `Action.noticeDestinations`, `Action.createdAt`, `Action.updatedAt`, `Action.deletedAt` and `Action.headers`. Validate typed inputs and HTTP and Grafana settings, implement optimistic updates and encrypt secure headers with write-only retain, rotate and remove semantics.
- [X] T013 [US1] Render notification context and validate bound and supplied input values before scheduling, freeze rendered operation, policy and secret versions, and persist redacted review data in `pkg/services/ngalert/responseactions/render.go`. Reuse the shared approval lifecycle for test and automatic requests.
- [X] T014 [P] [US1] Implement outbound HTTP dispatch in `pkg/services/ngalert/responseactions/http.go`. Validate and enforce destinations at each hop and at dial time using Grafana outbound policy, authorize secure-header forwarding independently and enforce the overall timeout.
- [X] T015 [P] [US1] Implement scoped org-owned Grafana execution in `pkg/services/ngalert/responseactions/grafana.go` for silences, annotations, pause and registered relative-path requests through existing authorization-aware services.
- [X] T016 [P] [US1] Sanitize request, response and error evidence before storage, logs or presentation in `pkg/services/ngalert/responseactions/evidence.go` following `data-model.md` `Attempt.evidence`. Include echoed-secret redaction, bounded body preview and truncation, empty missing response fields and redaction metadata.
- [X] T017 [US1] Implement durable claims, rolling quota reservation, lease fencing and recovery in `pkg/services/ngalert/responseactions/worker.go` and `pkg/services/ngalert/store/response_action_attempts.go`. Follow `data-model.md` for `Attempt.runUid`, `Attempt.ordinal`, `Attempt.reservedAt`, `Attempt.fencingToken`, `Attempt.startedAt`, `Attempt.endedAt`, `Attempt.outcome`, `Attempt.retryEligible`, `Admission.org` and `Admission.window`. Recheck current authority before dispatch, send the stable run idempotency key, retry eligible automatic-origin failures with one- and two-second backoff, and record or reconcile ambiguous delivery.
- [X] T018 [US1] Feed live observations after state processing and before notification filtering in `pkg/services/ngalert/schedule/alert_rule.go`; implement transactional episode advance, deduplicated run intents, deleted-action failures and retries of admission failures with the original observation in `pkg/services/ngalert/responseactions/episodes.go`. Follow `data-model.md` for `Episode.org`, `Episode.ruleUid`, `Episode.instanceFingerprint`, `Episode.generation`, `Episode.evaluationWatermark` and `Episode.state`; keep destination I/O off evaluator paths.
- [X] T019 [US1] Implement management CRUD and test routes in `pkg/services/ngalert/api/response_action_library.go` and the versioned OpenAPI contract in `pkg/services/ngalert/api/response_actions_openapi.yaml`. Publish authorized test-result details through the shared sanitized run projection.
- [X] T020 [US1] Generate the library and test client in `packages/grafana-api-clients/src/clients/alerting/responseActionsApi.ts` and build accessible library, secure-header editing, test results and rule attachment controls in `public/app/features/alerting/unified/responseActions/{ActionLibrary,ActionForm,RuleAttachments}.tsx`, using generated hooks and frontend OpenFeature gating.

## Phase 4 — US2 Respond from a notification (P1)

**Goal** Confirm anonymous acknowledgement and silence operations from delivered notifications.

**Independent test** Open a delivered 4h silence as a chat preview and in a signed-out browser, confirm twice, and verify a single correctly scoped silence. Verify custom scoped matchers, timeline acknowledgement, inert samples and rejection of altered or revoked links.

- [X] T021 [P] [US2] Test issuance, preview-only GET, same-origin confirmation, tamper and org policy rejection, matcher scopes, receipt replay and silence reconciliation in `pkg/services/ngalert/api/response_links_test.go` against the link contract.
- [ ] T022 [P] [US2] Test per-instance grouped alert output across Slack bot, Slack webhook, Teams, HTML email and webhook, plus template samples, in `pkg/services/ngalert/notifier/response_links_test.go`.
- [X] T023 [US2] Implement HA signing, authoritative lookup, immutable arguments, sample purpose and durable claim/receipt behavior in `pkg/services/ngalert/responseactions/links.go` and `pkg/services/ngalert/store/response_links.go`. Follow `data-model.md` for `Issued link and receipt.issuanceUid`, `Issued link and receipt.org`, `Issued link and receipt.alertReference`, `Issued link and receipt.operation`, `Issued link and receipt.arguments`, `Issued link and receipt.expiry`, `Issued link and receipt.purpose`, `Issued link and receipt.keyId` and `Issued link and receipt.result`. Bind run and anonymous claims to issuance and decision claims to issuance and actor.
- [X] T024 [US2] Implement silence scopes and stable issuance-key create and lookup at the Alertmanager boundary in `pkg/services/ngalert/notifier/silence_svc.go`. Apply quotas and existing validation, reject reserved matcher overrides and persist absolute times before dispatch. Enable anonymous silence only with safe reconciliation support.
- [X] T025 [US2] Persist acknowledgements with their receipts and project them on the instance timeline in `pkg/services/ngalert/responseactions/acknowledgements.go` and `pkg/services/ngalert/state/historian/response_actions.go`. Follow `data-model.md` for `Acknowledgement.episode`, `Acknowledgement.instance`, `Acknowledgement.ruleUid`, `Acknowledgement.issuanceUid`, `Acknowledgement.timestamp` and `Acknowledgement.actor`; use trusted Slack identity and thread updates only where verified and supported.
- [X] T026 [US2] Serve read-only GET and explicit CSRF-protected POST confirmation in `pkg/services/ngalert/api/response_links.go` and `pkg/api/response_links.go`, with generic refusals, live revalidation, safe login return for authenticated purposes, no caching or referrer leakage and token-free logs.
- [X] T027 [US2] Implement revisioned org-admin settings in `pkg/services/ngalert/api/response_action_settings.go` and `public/app/features/alerting/unified/responseActions/ResponseLinkSettings.tsx`; enforce disabling during issuance and confirmation, including previously delivered links.
- [ ] T028 [US2] Integrate live and inert preview resolvers in `pkg/services/ngalert/notifier/{alertmanager,templates}.go`. Coordinate the pinned `github.com/grafana/alerting` release for per-alert Slack, Teams and webhook renderers, update `go.mod` and `go.sum`, and update `emails/templates/partials/alerting/instance_details.mjml` and regenerate HTML. Support custom arguments and named Run links when the US3 operation is available.

## Phase 5 — US3 Request and review a gated change (P1)

**Goal** Request authorized manual operations and independently review and decide gated runs across channels.

**Independent test** Request a quorum-two rollback from a notification as an Editor and verify requester exclusion, duplicate votes, concurrent final decisions, rejection and expiry. Confirm automatic and test requests use the same policy.

- [X] T029 [P] [US3] Cover manual and decision routes, quorums one through three, concurrent final votes, duplicate results after quorum and rejection, expiry, deletion and revocation before dispatch in `pkg/services/ngalert/api/response_action_decisions_test.go`.
- [X] T030 [P] [US3] Cover authorized Run controls, sign-in and repeat decision results with MSW in `public/app/features/alerting/unified/responseActions/ManualRun.test.tsx`.
- [X] T031 [US3] Implement manual requests and decision endpoints in `pkg/services/ngalert/api/response_action_decisions.go` and `pkg/services/ngalert/responseactions/manual.go`. Validate the current org, rule, attachment, visible instance and allowed overrides, scope request IDs to actor and target and use shared snapshots and decisions. Extend `pkg/services/ngalert/api/response_actions_openapi.yaml` and regenerate clients.
- [X] T032 [US3] Register authenticated Run, Approve and Reject operations on the US2 confirmation path in `pkg/services/ngalert/responseactions/link_operations.go`, enforcing operation-specific authorization, safe login return, per-actor decision receipts and deadline-capped decision links.
- [X] T033 [US3] Deliver Slack or Teams pending-run notices with reviewed summaries and signed decision links via a durable run/destination outbox in `pkg/services/ngalert/responseactions/notices.go` and `pkg/services/ngalert/store/response_action_notices.go`.
- [X] T034 [US3] Add alert list and instance Run controls and the run review screen with state, outcome, quorum progress, expiry and eligible decisions in `public/app/features/alerting/unified/responseActions/{ManualRun,RunReview}.tsx`. Refresh the run after decisions and surface “Already approved by you” consistently.

## Phase 6 — US4 Diagnose and follow runs (P2)

**Goal** Show consistent permission-filtered evidence and sanitized curl exports.

**Independent test** As a rule-authorized Viewer inspect the same failed run in all three surfaces, compare evidence and export curl with a credential placeholder. Verify denied and cross-org reads and distinguish rendering, destination and network failures.

- [X] T035 [P] [US4] Test permission-filtered cursor pagination, author-only samples, outcome classification and echoed-secret redaction across detail and curl endpoints in `pkg/services/ngalert/api/response_action_history_test.go`.
- [X] T036 [P] [US4] Test timeline, rule Runs and central Runs navigation to the same evidence using MSW in `public/app/features/alerting/unified/responseActions/RunHistory.test.tsx`.
- [X] T037 [US4] Implement one permission-filtered history service and indexed store queries in `pkg/services/ngalert/responseactions/history.go` and `pkg/services/ngalert/store/response_action_history.go`. Filter permissions before page boundaries and order stably by creation time and UID; expose rule, instance, action and state filters.
- [X] T038 [US4] Implement detail/list and sanitized shell-quoted curl endpoints in `pkg/services/ngalert/api/response_action_history.go` and `pkg/services/ngalert/responseactions/curl.go`. Publish endpoints in `pkg/services/ngalert/api/response_actions_openapi.yaml` and regenerate clients.
- [X] T039 [US4] Hook history into the timeline projection in `pkg/services/ngalert/state/historian/response_actions.go` and wire timeline links, rule Runs tab and central Runs view in `public/app/features/alerting/unified/responseActions/{RunTimeline,RuleRuns,RunHistory}.tsx`. Reuse the same detail evidence and offer Copy as curl with sanitized placeholders.

## Phase 7 — Polish, release and cross-cutting validation

- [X] T040 [P] Implement bounded run and link retention in `pkg/services/ngalert/responseactions/retention.go`. Follow `data-model.md` for `Run.timestamps`, `Issued link and receipt.expiry` and `Admission.window`; prune terminal child data and elapsed admission entries while preserving replay guards.
- [X] T041 [P] Add registered, bounded-label run, duration, decision and link metrics in `pkg/services/ngalert/metrics/response_actions.go`, payload-free info logging in `pkg/services/ngalert/responseactions/telemetry.go` and usage reports by action type, attachment mode and link-triggered share in `pkg/services/ngalert/responseactions/usage.go`. Review against `contribute/backend/instrumentation.md`.
- [ ] T042 [P] Coordinate preview Terraform support in the provider repository's `internal/resources/grafana/resource_alerting_response_action.go` and `internal/resources/grafana/resource_alerting_rule_group.go`. Verify import, no-diff refresh, secure write-only rotation, stable identity, explicit clearing and disabled behavior using the management contract.
- [X] T043 [P] Document rollout, configuration, permissions, retention, retries, approvals and notification use, including AWX, Rundeck, Jenkins, GitHub and Kubernetes examples, in `docs/sources/alerting/response-actions.md`.
- [ ] T044 Validate upgrades, flag-off legacy round trips, quota and retention, telemetry, provider and receiver release dependencies, and SC-001–005 against `specs/001-alert-response-actions/quickstart.md`. Run SQL matrix, race, RTL and Playwright checks, and record preview usability results. Stage backend and frontend changes for separate review.


### Implementation validation

- Built and ran the Grafana executable. A live sample run reached the worker and recorded the expected destination rejection. Added a regression test for resolving the requester against the legacy user store.
- Passed the affected Go package build, response-action race tests, targeted API, rule, settings, and authorization tests, and SQLite, PostgreSQL 17.4, and MySQL 8.0.32 integration checks.
- Passed the frontend production build, TypeScript checks, focused lint and React Testing Library tests. Passed grouped HTML email rendering and instance-scoped inert template preview tests. Regenerated the API client, email template, and feature-flag artifacts. Passed the Playwright sample-run smoke test against the compiled Grafana server.
- The pinned receiver dependency still needs the Slack, Teams, and webhook renderers and custom template helper. The complete receiver matrix and Terraform provider verification depend on changes outside this working tree. Preview usability sessions are pending.

## Dependencies and parallel execution

- Setup → foundation → story increments → final validation. T003 and T004 precede T007 and T008. T005 precedes T006. T009 follows the shared service work.
- US1 starts after the foundation. After T013, T014–T016 can run together before T017.
- US2 starts after the foundation and can overlap US1. T021 and T022 can run together. T024 and T025 can proceed together after T023, before confirmation integration.
- US3 uses US1 snapshots and the US2 authenticated confirmation path. T029 and T030 can run together after their contracts and prerequisites are available. Finish T032 before validating end-to-end Run buttons and decision links.
- US4 uses US1 evidence and run storage and can start once those are available. T035 and T036 can run together. Coordinate shared API description and timeline files with US3 and US2 respectively.

## Implementation strategy

Deliver US1 as the first demoable increment, with sample and real-instance execution, reusable attachments and HA firing and resolution behavior. Validate US2's anonymous flows independently, then add US3's authenticated notification and approval flows. Add US4's consolidated diagnostics as soon as the run evidence is available. Preview release requires the full acceptance pass and the matching receiver and provider releases.
