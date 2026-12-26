---
description: "Implementation tasks for Alert Response Actions"
---

# Tasks: Alert Response Actions

**Inputs** — [Specification](spec.md), [implementation plan](plan.md), [data model](data-model.md), [research](research.md), [interfaces](contracts/interfaces.md) and [validation quickstart](quickstart.md).

Paths are repository-relative. Within each phase, write the named tests first and see them fail for the missing behavior. Use the repository frontend testing strategy for RTL/MSW, fake time for timers and TestIntegration-prefixed tests for the SQL matrix.

## Phase 1: Setup

- [X] T001 Register alertingResponseActions in `pkg/services/featuremgmt/registry.go`, generate toggles, and load instance enablement, retention and attempt limits from `conf/defaults.ini` in `pkg/setting/setting_unified_alerting.go`. Expose effective availability to the frontend. Use the preview defaults in FR-020/023.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Register additive migrations in `pkg/services/sqlstore/migrations/ualert/response_actions.go` for the entities and indexes in data-model.md, including attachment fields on live and versioned rules. Verify upgrade from existing rows on SQLite, MySQL and PostgreSQL.
- [X] T003 [P] Implement reader, writer and delegable approver fixed roles and grants in `pkg/services/ngalert/accesscontrol/response_actions.go`. Provide distinct library, folder execution, approval and evidence-read checks per contracts/interfaces.md.
- [X] T004 [P] Define versioned command/result DTOs in `pkg/services/ngalert/api/response_actions_types.go` per contracts/interfaces.md, including request IDs, optimistic versions, masked read shapes, run states and standard error mappings.
- [X] T005 Wire the gated service into `pkg/services/ngalert/ngalert.go` and `pkg/server/wire.go` and run make gen-go. Check both gates on routes, evaluation, confirmation and dispatch, stop processing on disable and reconcile durable work and elapsed deadlines on re-enable.
- [ ] T006 Implement shared opaque intent issuance, read-only preview and idempotent, nonce-protected confirmation routing in `pkg/services/ngalert/responseactions/intents.go` and `pkg/services/ngalert/api/response_links.go`. Bind login return to the same intent, check current org, settings, rule and permissions, refuse unsupported operations, and make this available to authenticated reviews and account-free responses. Apply [data-model.md](data-model.md) to `Response intent / acknowledgement.digest of random handle`, `Response intent / acknowledgement.org`, `Response intent / acknowledgement.stable rule identity`, `Response intent / acknowledgement.folder`, `Response intent / acknowledgement.instance`, `Response intent / acknowledgement.labels`, `Response intent / acknowledgement.allowed operation`, `Response intent / acknowledgement.exact matchers`, `Response intent / acknowledgement.duration`, `Response intent / acknowledgement.comment`, `Response intent / acknowledgement.attachment or run UID`, `Response intent / acknowledgement.originating delivery reference`, `Response intent / acknowledgement.idempotency key`, `Response intent / acknowledgement.outcome`, `Response intent / acknowledgement.time`, `Response intent / acknowledgement.verified actor`.
- [ ] T007 Implement the private org execution identity and bounded resource authorization in `pkg/services/ngalert/responseactions/principal.go`, including concurrent first use and rejection of unclassifiable or cross-org internal operations. Apply [data-model.md](data-model.md) to `Org settings / execution principal.Org response-buttons flag`, `Org settings / execution principal.approver delegation`, `Org settings / execution principal.unique service account binding`.

## Phase 3: US1 — Restart the worker that fired the alert (P1, MVP)

**Goal** — Configure and test one reusable action and launch it once per affected worker and firing episode.

**Independent test** — Follow SC-001 and SC-005 with a recording receiver. Verify the rendered sample and real-instance response, four launches across two workers and two episodes on three replicas, correct per-instance destinations and separate optional recovery runs.

- [ ] T008 [P] [US1] Cover library CRUD, provenance, secret preservation, conflicts, test submission and authorized result polling from contracts/interfaces.md in `pkg/services/ngalert/api/response_actions_test.go`.
- [ ] T009 [P] [US1] Exercise stale ticks, replica races/restarts, backoff, claim loss, concurrent capacity reservations and safe rendered redirects using recording receivers in `pkg/services/ngalert/responseactions/dispatch_test.go`.
- [ ] T010 [P] [US1] Cover both versioned rule schemas, legacy ruler, import/export and omitted-versus-empty updates in `pkg/services/provisioning/alerting/response_actions_test.go`. Cover author, test and attach journeys with RTL/MSW in `public/app/features/alerting/unified/ResponseActionEditor.test.tsx`.
- [X] T011 [US1] Implement validated, encrypted and versioned library storage in `pkg/services/ngalert/responseactions/library.go`. Apply [data-model.md](data-model.md) to `Action / revision.Org`, `Action / revision.UID`, `Action / revision.name`, `Action / revision.description`, `Action / revision.active revision`, `Action / revision.type`, `Action / revision.input declarations`, `Action / revision.HTTP or Grafana configuration`, `Action / revision.quorum`, `Action / revision.eligible approver selectors`, `Action / revision.HTTP status sets`, `Action / revision.method`, `Action / revision.timeout`, `Action / revision.header syntax`, `Action / revision.secure header values`. Expose org-scoped provisioning CRUD with optimistic updates, masked reads and attached-action conflict through `pkg/services/ngalert/api/api_provisioning.go`.
- [ ] T012 [US1] Extend `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, regenerate with make gen-apps and carry attachments through conversion, registry storage, SQL versions, ruler and `pkg/services/provisioning/alerting/rules_types.go`. Preserve omission and support explicit clearing. Enforce attachment authorization at save and reauthorize expanded grants. Apply [data-model.md](data-model.md) to `Attachment.UID`, `Attachment.org action UID`, `Attachment.input bindings`, `Attachment.firing mode`, `Attachment.onResolve`, `Attachment.scoped authority`.
- [ ] T013 [US1] Implement immutable proposal rendering in `pkg/services/ngalert/responseactions/proposal.go` with all FR-003 template variables, typed bindings, revision-specific encrypted secrets and pre-dispatch diagnostics. Apply the same pending/ready gate to every trigger. Apply [data-model.md](data-model.md) to `Run / proposal.UID`, `Run / proposal.org`, `Run / proposal.rule`, `Run / proposal.folder`, `Run / proposal.attachment`, `Run / proposal.action/revision`, `Run / proposal.instance labels/fingerprint`, `Run / proposal.episode`, `Run / proposal.edge`, `Run / proposal.trigger`, `Run / proposal.requester/source`, `Run / proposal.authorization grant`, `Run / proposal.approver policy`, `Run / proposal.typed inputs`, `Run / proposal.immutable rendered request`, `Run / proposal.encrypted secret references`, `Run / proposal.timestamps`, `Run / proposal.state`, `Run / proposal.duration`, `Run / proposal.diagnostic`.
- [ ] T014 [US1] Observe effective firing and genuine resolution before notification filtering in `pkg/services/ngalert/state/manager.go`; commit ordered cursor and all matching intents atomically in `pkg/services/ngalert/responseactions/episodes.go`. Handle Recovering, missing series, transient write failures and restart per research.md. Apply [data-model.md](data-model.md) to `Episode cursor.org/rule/instance fingerprint`, `Episode cursor.canonical labels`, `Episode cursor.scheduled evaluation tick`, `Episode cursor.open flag`, `Episode cursor.episode number`.
- [ ] T015 [US1] Implement HTTP delivery in `pkg/services/ngalert/responseactions/http.go` with notification proxy/TLS and destination controls on connection and redirects, cross-origin secure-header removal, accepted status handling and end-to-end timeout.
- [ ] T016 [US1] Implement silence, annotation, pause and bounded local Grafana API adapters in `pkg/services/ngalert/responseactions/grafana.go`. Validate method, local target and referenced resources against the configuring actor's grant before using the org identity.
- [ ] T017 [US1] Implement in-process polling, atomic capacity reservation and single-owner attempt claims in `pkg/services/ngalert/responseactions/dispatcher.go`. Persist masked evidence before publishing results, redact before truncating, discard obsolete executable secrets, retry eligible automatic failures on the original run and record unknown outcome on abandoned claims. Apply [data-model.md](data-model.md) to `Attempt.Run UID`, `Attempt.ordinal`, `Attempt.scheduled time`, `Attempt.claim token`, `Attempt.initiation/deadline`, `Attempt.completion`, `Attempt.sanitized sent method/final URL/headers/body`, `Attempt.received status/headers/body prefix`, `Attempt.error`, `Attempt.remote-outcome certainty`. Apply [data-model.md](data-model.md) to `Capacity.Org-scoped serialization row`, `Capacity.indexed attempt reservations`.
- [X] T018 [US1] Implement the test endpoint and authorized detail polling in `pkg/services/ngalert/api/response_actions.go`, using the shared proposal and execution pipeline for sample and real instances. Make command resubmission idempotent.
- [ ] T019 [US1] Generate Swagger and typed clients for the library/test interfaces and implement the gated library navigation, CRUD, secure header editing and sample/real test results in `public/app/features/alerting/unified/ResponseActionEditor.tsx`. Respect read/write permissions.
- [ ] T020 [US1] Integrate action selection, typed bindings, firing mode and optional recovery into the Grafana-managed rule form and save/load flow in `public/app/features/alerting/unified/rule-editor/ResponseActionsStep.tsx`.
- [ ] T021 [US1] Coordinate the external 13.3 provider resource and rule-group block against `specs/001-alert-response-actions/contracts/interfaces.md`. Verify provider apply/read/import/plan with stable IDs, sensitive inputs and no drift using the compatibility exercise in quickstart.md. Record the tested provider version there.

## Phase 4: US2 — Approve a production rollback (P1)

**Goal** — Hold a requested operation until distinct eligible reviewers authorize the captured proposal.

**Independent test** — Request a rollback through Slack with quorum two. Count the same user's chat and Grafana approvals once, reject self-approval, race the final vote, and verify one launch of the reviewed revision. Repeat with rejection and expiry and verify zero launches.

- [ ] T022 [P] [US2] Cover manual-run and decision endpoint contracts, every trigger and quorum, concurrent votes, expiry and edits to pending actions in `pkg/services/ngalert/api/response_action_decisions_test.go`.
- [ ] T023 [P] [US2] Cover requester, delegated reviewer, duplicate vote and closed-run UI states in `public/app/features/alerting/unified/ResponseActionReview.test.tsx`.
- [X] T024 [US2] Implement manual attachment resolution and idempotent run creation in `pkg/services/ngalert/api/response_action_runs.go`. Validate mode, current org, folder execution authority, exact instance, action and typed inputs for list, detail and authenticated link entry points.
- [X] T025 [US2] Implement transactional decisions and deadline reconciliation in `pkg/services/ngalert/responseactions/decisions.go` and expose the decision endpoint in `pkg/services/ngalert/api/response_action_decisions.go`. Check previous authorized votes before closed status, return “Already approved by you”, serialize rejection/expiry/quorum and release only the immutable approved proposal. Apply [data-model.md](data-model.md) to `Decision.Org`, `Decision.run UID`, `Decision.authenticated user UID`, `Decision.approve/reject`, `Decision.source`, `Decision.time`.
- [ ] T026 [US2] Notify designated users/teams on pending runs and render authenticated Run, Approve and Reject links via the shared intent service in `pkg/services/ngalert/notifier/response_action_reviews.go`. Connect Slack manual requests and review confirmation to the same commands as Grafana.
- [ ] T027 [US2] Add quorum and eligible user/team policy controls to `public/app/features/alerting/unified/ResponseActionEditor.tsx`. Integrate manual requests into the alert list and instance view and implement signed-in confirmation/review in `public/app/features/alerting/unified/ResponseActionReview.tsx`, showing requester, target, inputs, decisions and result. Regenerate decision and run clients.

## Phase 5: US3 — Silence the affected region from chat (P1)

**Goal** — Let signed-out responders confirm exactly the acknowledgement or silence offered for a specific instance.

**Independent test** — Preview grouped notifications in both Slack modes, Teams and email. Confirm one instance on a phone, verify default durations, custom eight-hour region matchers and acknowledgement-only timeline entries. Disable buttons and retry an old link.

- [ ] T028 [P] [US3] Cover preview, confirmation, settings and responseLink contracts in `pkg/services/ngalert/api/response_links_test.go`, including repeated confirms, changed parameters, cross-org sessions, deleted rules and post-delivery disablement.
- [ ] T029 [P] [US3] Add channel fixtures and assertions for default buttons, repeated attachments, grouped instances, webhook keys and inert sample previews in `pkg/services/ngalert/notifier/response_links_test.go`.
- [ ] T030 [US3] Implement scope-specific silence and acknowledgement confirmation in `pkg/services/ngalert/responseactions/confirm.go`, applying stored parameters through the scoped org principal, recording outcome/time and verified attribution or link responder, and publishing timeline activity and channel follow-up or shared outcome.
- [ ] T031 [US3] Extend notification/template integration in `pkg/services/ngalert/notifier/alertmanager.go` and `emails/templates/ng_alert_notification.mjml`. Bind responseLink to each alert and issue the contract's buttons and webhook responseLinks only when eligible. Support both Slack modes, Teams, HTML email, custom templates and sample preview. Pin the coordinated upstream notification changes in `go.mod` and rebuild email assets.
- [ ] T032 [US3] Implement org Admin settings GET/PUT in `pkg/services/ngalert/api/response_action_settings.go`, generate the API client and integrate the response-buttons control in `public/app/features/alerting/unified/Settings.tsx`. Check the effective setting at both issuance and confirmation.
- [ ] T033 [US3] Register the signed-out mobile preview and confirmation route in the Grafana frontend and implement it in `public/app/features/alerting/unified/ResponseLinkConfirmation.tsx`. Display issued instance, effect, scope, duration, verified outcome and explicit confirmation; preserve authenticated flow for privileged operations.

## Phase 6: US4 — Diagnose a failed job with the rotation (P2)

**Goal** — Let a folder Viewer diagnose the same masked run from every history surface and let an author reproduce the request.

**Independent test** — Return a diagnostic echoing a secure header on an empty-host job. Compare run ID, empty host and response across all three views. Replay with a local credential and verify access disappears after folder permission removal.

- [ ] T034 [P] [US4] Test list/detail/export contracts, paging, moved/deleted rules, folder revocation, secret echoes at the capture boundary and safely quoted replay in `pkg/services/ngalert/api/response_action_history_test.go`.
- [ ] T035 [P] [US4] Exercise Viewer navigation, consistent evidence, filters, curl placeholders and unavailable launch controls in `public/app/features/alerting/unified/ResponseActionRuns.test.tsx`.
- [ ] T036 [US4] Implement a shared history query and export in `pkg/services/ngalert/responseactions/history.go` and `pkg/services/ngalert/api/response_action_history.go`. Apply current folder authorization before totals or cursor pagination and retained-folder fallback on deletion. Return redacted proposals, decisions, attempts, diagnostics and shell-quoted curl with named local secret placeholders.
- [ ] T037 [US4] Regenerate history clients and build shared detail, filtered org Runs page, rule Runs tab and timeline links in `public/app/features/alerting/unified/ResponseActionRuns.tsx` and `public/app/features/alerting/unified/RuleViewer.tsx`. Render untrusted evidence as text and limit last-run status to rule detail.
- [X] T038 [US4] Implement batched retention of terminal evidence and child records in `pkg/services/ngalert/responseactions/retention.go`, preserving episode cursors and live-rule link intents. Validate with fake time.

## Phase 7: Polish and cross-cutting concerns

- [ ] T039 [P] Implement committed-event accounting in `pkg/services/ngalert/metrics/response_actions.go` per FR-025 and contribute/backend/instrumentation.md. Register bounded metrics once, log one informational terminal outcome with the specified fields per logical run, and supply usage stats by type, mode and link share.
- [X] T040 [P] Document configuration, permissions, review, masking, retry uncertainty and AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes in `docs/sources/alerting/response-actions/_index.md`.
- [ ] T041 Run make i18n-extract and verify generated outputs, targeted Go/Jest tests, SQL matrix and SC-001 through SC-005 using `specs/001-alert-response-actions/quickstart.md`. Verify disable/re-enable, mixed-version attachment preservation and all-evaluator readiness before HA enablement.
- [ ] T042 Record release gates and dependency versions in `specs/001-alert-response-actions/quickstart.md`. Verify 13.3 preview (March 24, 2027, flag off), Cloud from April 7 and 13.5 GA (June 16, flag on) against plan.md at their respective release gates.

## Dependencies and parallel execution

Setup → foundation → US1 execution MVP. US2 integrates manual approvals with that executor. US3 uses the shared intent foundation and US1 silence adapter; integrate authenticated buttons with US2. US4 can start against US1 evidence while US2 and US3 proceed. Complete cross-story verification after all integrations.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | Author the endpoint, dispatcher and provisioning/UI test tasks in separate files. |
| US2 | Write decision API tests alongside review UI tests. |
| US3 | Write confirmation/settings tests alongside channel fixtures. |
| US4 | Write history authorization tests alongside Viewer navigation tests. |

## Implementation strategy

Deliver the foundation and US1 first behind the preview gate. Demonstrate the HA worker restart before adding approval and chat delivery. Keep backend and frontend changes independently deployable, regenerate clients against each landed API increment, and validate each story at its independent checkpoint. Coordinate external provider and notification releases before announcing preview.
