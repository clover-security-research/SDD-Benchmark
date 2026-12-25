---

description: "Task list for Alert Response Actions"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md`, the plan's Testing section and SC-001, SC-005, SC-006, SC-007 and SC-008 require them. Write each story's tests before its implementation and check that they fail first.

**Organization**: Tasks are grouped by user story. Within a story, backend and frontend are separate groups because they must ship as separate pull requests.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no dependency on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1 to US8)
- **(R4)**, **(FR-020)**: the decision in research.md or the requirement in spec.md that governs the task

## Conventions

- `RA/` = `pkg/services/ngalert/responseactions/`, `NG/` = `pkg/services/ngalert/`, `UI/` = `public/app/features/alerting/unified/`. All other paths are relative to the repository root.
- `data-model.md` `Entity.field` names a field under the heading of that entity in [data-model.md](./data-model.md) (Action, Attachment, Firing episode, Run, Approval, Timeline event, Sent message, Link key, Run cap, Org setting, Response link). That document is the only source for the field's limits, allowed values and nullability; tasks do not repeat them.
- Go tests use `testing/synctest`, never sleeps. Tests named `TestIntegration*` run on SQLite, MySQL and PostgreSQL. Frontend tests follow the `frontend-testing-strategy` skill and `UI/TESTING.md`.
- Generated files are never edited by hand. Do not run `git push` without human approval.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and package skeleton

- [X] T001 Register `alertingResponseActions` in `pkg/services/featuremgmt/registry.go` (owner Alerting, `Expression: "false"`, Go and React targets, `LegacyGo`, R20) and run `make gen-feature-toggles`
- [X] T002 [P] Add the `[unified_alerting.response_actions]` section with comments and defaults from contracts/configuration.md to `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create the package with `RA/doc.go`, stating its boundaries: `render`, `httpaction`, `grafanaaction` and `links` do not import each other, and nothing sends except through the executor

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, permissions, models and schema used by every story (delivery step B1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Parse the section into `UnifiedAlertingSettings` in `pkg/setting/setting_unified_alerting.go`, with tests in `pkg/setting/setting_unified_alerting_test.go`: defaults, limits, and a startup error for every invalid value. An unreadable `blocked_destinations` must never become an empty list (depends on T002)
- [X] T005 [P] Add `alert.actions:read`, `:write` and `:approve` to `pkg/services/accesscontrol/models.go`, and the three fixed roles plus the additions to the combined alerting roles to `NG/accesscontrol/roles.go`, granted as in contracts/configuration.md. Put `approve` only in the approver and admin roles. Extend `NG/accesscontrol/roles_test.go` (FR-063)
- [X] T006 Map the new permissions in `pkg/services/authz/rbac/mapper.go` and extend its tests (depends on the constants from T005)
- [X] T007 [P] Create `NG/models/response_actions.go` with the types, enums and state constants for all entities in data-model.md, their structural validation, the `errorReason` codes from contracts/http-api.md, and `errutil` errors. Implement the limits of `data-model.md` `Action.type`, `Action.settings`, `Action.inputs`, `Action.approval_quorum`, `Attachment.mode`, `Attachment.inputs`, `Run.trigger_type`, `Run.transition`, `Run.state`, `Approval.decision`, `Approval.source`, `Timeline event.operation` and `Timeline event.origin`. Tests in `NG/models/response_actions_test.go`
- [X] T008 Create `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with the 8 tables, the 3 new columns and all indexes, and register it at the end of the ualert calls in `pkg/services/sqlstore/migrations/migrations.go`. Column types, nullability and unique keys come from data-model.md, in particular:
  - `data-model.md` `Action.uid`, `Action.name`, `Action.secure_values`, `Action.destination_hash`, `Action.approval_receiver_uid`, `Action.created_by`, `Action.updated_by`
  - `data-model.md` `Firing episode.rule_uid`, `Firing episode.labels_hash`, `Firing episode.episode_id`, `Firing episode.state`, `Firing episode.close_reason`
  - `data-model.md` `Run.uid`, `Run.dedup_key`, `Run.requester_id`, `Run.requester_name`, `Run.expires_ms`, `Run.approval_notified_ms`, `Run.sealed_request`, `Run.destination_hash`, `Run.error_reason`, `Run.owner`, `Run.heartbeat_ms`
  - `data-model.md` `Run.action_uid`, `Run.action_type`, `Run.rule_uid`, `Run.rule_title`, `Run.labels_hash`, `Run.labels`, `Run.episode_id`, `Run.error`, `Run.created_ms`, `Run.started_ms`, `Run.finished_ms`
  - `data-model.md` `Timeline event.rule_uid`, `Timeline event.labels_hash`, `Timeline event.silence_id`, `Timeline event.matchers`, `Timeline event.duration_ms`, `Timeline event.comment`, `Timeline event.actor_name`, `Timeline event.actor_user_id`, `Timeline event.created_ms`, `Timeline event.ends_ms`
  - `data-model.md` `Sent message.rule_uid`, `Sent message.labels_hash`, `Sent message.integration_uid`, `Sent message.channel`, `Sent message.message_ts`, `Sent message.created_ms`
  - `data-model.md` `Action.description`, `Action.created_ms`, `Action.updated_ms`, `Approval.user_name`, `Approval.created_ms`, `Link key.created_ms`
  - `data-model.md` `Approval.run_id`, `Approval.user_id`; `Timeline event.uid`, `Timeline event.active_key`; `Link key.kid`, `Link key.secret`; `Run cap.window_start_ms`; `Org setting.response_links_disabled`
  - `response_actions` on `alert_rule` and `alert_rule_version`, as in `data-model.md` section "Attachment"
- [X] T009 [P] Register `alert_response_action.secure_values`, `alert_response_run.sealed_request` and `alert_response_link_key.secret` in `pkg/services/secrets/migrator/migrator.go`, with the same base64 encoding that the store will use, and test re-encryption and rollback of a row in each (R22; depends on T008)
- [X] T010 [P] Add the new tables to organisation deletion in `pkg/services/org/orgimpl/store.go`, deleting approvals (which are found through their run) correctly, and extend its integration test (depends on T008)
- [X] T011 [P] Create `NG/metrics/response_actions.go` with the four metrics in contracts/configuration.md, using `promauto.With(reg)`, fixed label values and full names, and expose it from `NG/metrics/ngalert.go`. Read `contribute/backend/instrumentation.md` first (R21)
- [X] T012 Create `RA/service.go` with the `Service` struct, its narrow dependency interfaces, and `Enabled(ctx)` = toggle **and** setting, evaluated on every call. Construct it in `AlertNG.init()` and start it in `AlertNG.Run()` in `NG/ngalert.go`; run `make gen-go` if constructor signatures change (R1; depends on T001, T004, T007, T011)

**Checkpoint**: Grafana starts and migrates on all three databases, with no change in behaviour whether the toggle is on or off

---

## Phase 3: User Story 1 - Fix an alert automatically with an HTTP action (Priority: P1) 🎯 MVP

**Goal**: Define an HTTP action, test it, attach it to a rule, and have it run exactly once per firing episode on any number of replicas

**Independent Test**: Create an HTTP action pointing at a test receiver, attach it in Automatic mode, make the rule fire with three replicas, and confirm that the receiver got exactly one request with the alert's values (quickstart scenarios 1 and 2)

### Tests for User Story 1 ⚠️

- [X] T013 [P] [US1] Rendering tests in `RA/render/render_test.go`: every row of the escaping table in R9, ambiguous contexts and forbidden constructs refused on save, missing labels, output limit; fuzz tests that hostile values never change URL, header or JSON structure
- [X] T014 [P] [US1] Destination policy and client tests in `RA/httpaction/policy_test.go` and `RA/httpaction/client_test.go`: mapped, NAT64 and 6to4 addresses, DNS answer changing between lookups, redirect to a blocked or disallowed host, credentials dropped on change of scheme, host or port and not restored, redirect limit, one deadline for everything, no environment proxy
- [X] T015 [P] [US1] Redaction tests in `RA/httpaction/redact_test.go`: raw, base64, URL-encoded and JSON-escaped echoes, token part of `Bearer` and `Basic`, a secret crossing the 4 KiB limit, cookies and well-known credential headers not marked secure (FR-057)
- [X] T016 [P] [US1] Library service tests in `RA/service_test.go`: validation, version conflict, secrets required after a change of destination or un-securing a header, no secret in any result, delete refused with only readable rule names, isolation between orgs
- [X] T017 [P] [US1] Observer tests in `RA/observer_test.go`: the instance state table in R4, never blocks, coalesces per instance, no run for alerts already firing when an action is attached or the feature is turned on
- [X] T018 [P] [US1] Executor tests with `synctest` in `RA/executor_test.go`: retry only for automatic runs on network errors and 5xx, same run ID on every attempt, heartbeat loss cancels the request, final write refused for a non-owner, changed destination fails the run, nothing executes while disabled, per-org and global concurrency limits
- [X] T019 [P] [US1] `TestIntegrationResponseActionEpisodes` in `NG/store/response_actions_integration_test.go`: 1,000 episodes with 3 competing observers give exactly 1,000 runs, including late and restarted replicas, re-fire, resolve runs, competing claims and the run cap across replicas (SC-001)
- [X] T020 [P] [US1] API tests in `pkg/tests/api/alerting/api_response_actions_test.go`: action endpoints and test runs as Viewer, Editor, Admin, service account, anonymous and a user of another org; `404` for everything while disabled
- [X] T021 [P] [US1] Attachment tests with the field absent, empty and set, in `pkg/tests/api/alerting/api_response_actions_rules_test.go` (ruler, provisioning, exports, versions, restore from trash, Prometheus conversion) and `pkg/tests/apis/alerting/rules/alertrule/` (both API versions and conversion between them)

### Backend: rendering and sending (B2)

- [X] T022 [P] [US1] Implement `RA/render/`: parse with the notification template functions, work out the output position by rewriting the parse tree, append escapers, reject ambiguous templates, and expose exactly the data listed in FR-003 (R9)
- [X] T023 [P] [US1] Implement `RA/httpaction/policy.go`: operator allow and block lists (CIDR, IP, host, `*.` wildcard; block always wins), address unwrapping, and matching of the action's `allowedHosts`
- [X] T024 [US1] Implement `RA/httpaction/client.go`: dedicated client with a `net.Dialer.Control` check on the connected address, at most 5 policy-checked redirects, bounded response reading and `X-Grafana-Run-Id` (R10; depends on T023)
- [X] T025 [P] [US1] Implement `RA/httpaction/redact.go` for requests, responses, redirect URLs and error texts, applied before anything is stored or logged. Bound the stored body as in `data-model.md` `Run.response_body`

### Backend: library and attachments (B3)

- [X] T026 [US1] Implement the action store in `NG/store/response_actions.go`: CRUD filtered by org, optimistic locking on `data-model.md` `Action.version`, and secure values encrypted through `secrets.Service`
- [X] T027 [US1] Add `ResponseActions` to `AlertRule` in `NG/models/alert_rule.go`, including `Copy`, `Diff` and `AlertRuleWithOptionals.HasResponseActions` with `PatchPartialAlertRule`. Apply `data-model.md` `Attachment.actionUid` and `Attachment.runOnResolve`, the per-rule limit, and the refusal on recording rules from the Attachment section
- [X] T028 [US1] Persist attachments in `NG/store/rules/`: `models.go`, `compat.go`, `EqualSpec` handling and `deltas.go`, versions and trash, and a query for rules by action UID (SQL pre-filter, then parse and verify, R3). Add a test in `NG/schedule/registry_test.go` that attachments do **not** change the scheduler fingerprint (depends on T008, T027)
- [X] T029 [US1] Implement the library in `RA/service.go`: create, update, delete, list and get with the validation rules in data-model.md for `data-model.md` `Action.name`, `Action.type`, `Action.settings`, `Action.inputs` and `Action.destination_hash`; re-entry of secrets (FR-007); audit fields (FR-011); delete conflict (FR-010). **Refuse `requires_approval` until T106 and type `grafana` until T111**, so that neither is accepted without being enforced (depends on T022, T023, T026, T028)
- [X] T030 [US1] Implement the shared attachment validator in `RA/attachments.go`: the action exists in the org, inputs match type and required flag (FR-009), mode, limits and duplicates (depends on T026, T027)
- [X] T031 [P] [US1] Add `response_actions` to the ruler API: `NG/api/tooling/definitions/cortex-ruler.go`, `NG/api/validation/api_ruler_validation.go`, `NG/api/api_ruler.go`, `NG/api/api_ruler_export.go`, `NG/api/compat/compat.go` and version history; absent means unchanged (depends on T030)
- [X] T032 [P] [US1] Add it to the provisioning API: `NG/api/tooling/definitions/provisioning_alert_rules.go`, `NG/provisioning/alert_rules.go`, `NG/rules/legacy/service.go`, and YAML, JSON and HCL export with `NG/api/hcl/hcl_test.go` (depends on T030)
- [X] T033 [P] [US1] Add `responseActions` to `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, run `make gen-apps app=alerting/rules`, and support it in `apps/alerting/rules/pkg/app/convert/convert.go`, `apps/alerting/rules/pkg/app/alertrule/validator.go`, `pkg/registry/apps/alerting/rules/alertrule/compat.go`, `pkg/registry/apps/alerting/rules/alertrule/legacy_storage.go` and `pkg/registry/apps/alerting/rules/conversion.go`, telling absent from empty (depends on T030)
- [X] T034 [P] [US1] Keep existing attachments in Prometheus conversion (`NG/api/api_convert_prometheus.go`, `NG/prom/convert.go`) and the external ruler sync (`NG/rulesync/syncer.go`) (depends on T028)
- [X] T035 [P] [US1] Leave attachments out of migration snapshots and report it in `pkg/services/cloudmigration/cloudmigrationimpl/snapshot_mgmt_alerts.go`, with a test (depends on T027)

### Backend: observing and executing (B4)

- [X] T036 [US1] Implement the episode store in `NG/store/response_actions_episodes.go`: prepare in its own transaction, then open and close by compare-and-set with run insertion in the same transaction, in `labels_hash` order. Semantics of `data-model.md` `Firing episode.state`, `Firing episode.opened_tick_ms`, `Firing episode.closed_tick_ms` and `Firing episode.close_reason` (R4, R22)
- [X] T037 [US1] Implement the run store in `NG/store/response_actions_runs.go`: insert, conditional state changes, claim, heartbeat, finish by owner only, and lookup by UID. Build `data-model.md` `Run.dedup_key` as listed there, and enforce the transitions of `Run.state`. Implement the cap counter on `data-model.md` `Run cap.window_start_ms` and `Run cap.count` (R6)
- [X] T038 [US1] Implement run creation in `RA/runs.go`, shared by all triggers: validate the values stored in `data-model.md` `Run.inputs`, render once, store the redacted `data-model.md` `Run.request` and the encrypted `Run.sealed_request` with placeholders for stored secrets, copy `Run.destination_hash`, `Run.action_name` and `Run.action_version`, and record failures before sending as failed runs (R8; depends on T022, T025, T029, T037)
- [X] T039 [US1] Implement `RA/observer.go`: non-blocking `Observe()`, pending work coalesced per rule, 4 workers with batches of up to 100, comparison with the last confirmed level, and the 5-minute rule for never-observed firing instances (R4, R5; depends on T036, T038)
- [X] T040 [US1] Call `Observe()` with the transitions and `e.scheduledAt` after `ProcessEvalResults` in `NG/schedule/alert_rule.go`, through an interface in `NG/schedule/schedule.go`. Do nothing on pause, edit or delete (depends on T039)
- [X] T041 [US1] Implement `RA/executor.go`: immediate attempt plus 5-second poll, claim, run cap, checks that the feature is on, the rule exists (else cancel) and the destination is unchanged, sending, retries, 30-second heartbeat, and the final write that clears the sealed request. Record `data-model.md` `Run.attempts`, `Run.response_status`, `Run.response_headers`, `Run.response_truncated` and `Run.error_reason` (R6; depends on T024, T038)
- [X] T042 [US1] Implement the one-minute sweep in `RA/maintenance.go`: runs with an old `data-model.md` `Run.heartbeat_ms` become `interrupted`, queued runs of deleted rules are cancelled, held runs older than 5 minutes fail with `feature_disabled`, and old run-cap rows are deleted (FR-026, FR-065; depends on T037)
- [X] T043 [US1] Implement **Test** in `RA/runs.go`: stored or unsaved definition, sample data or a real instance resolved on the server from its hash or labels, through the normal creation and executor path, following FR-007 for stored secrets (FR-008; depends on T038, T041)
- [X] T044 [US1] Define the action endpoints, the test endpoint and `GET /api/v1/response-action-runs/{RunUID}` in `NG/api/tooling/definitions/response_actions.go` as in contracts/http-api.md (tagged `stable`), generate stubs with `make -C pkg/services/ngalert/api/tooling all`, and implement `NG/api/api_response_actions.go`, `NG/api/authorization.go` and registration in `NG/api/api.go` (depends on T029, T043)
- [X] T045 [US1] Implement run read authorization in `NG/accesscontrol/response_actions.go`: `alert.rules:read` and `folders:read` on the rule's current folder; runs without a rule only for org admins and the tester; `404` otherwise (FR-059). Use it in the run endpoint from T044
- [X] T046 [US1] Add **Response actions** to the Alerting navigation in `pkg/services/navtree/navtreeimpl/navtree.go` behind the toggle, setting and `alert.actions:read`, with a test. Then run `make swagger-gen` and commit the regenerated specifications (depends on T044)

### Frontend: library, editor and attaching (F1, separate pull request)

- [X] T047 [US1] Regenerate the API client with `pnpm generate-apis`, and add `UI/api/responseActionsApi.ts` wrapping the generated legacy client (`app/api/clients/legacy`) with cache tags only, no hand-written endpoints (depends on T046)
- [X] T048 [P] [US1] Add the permissions to `public/app/types/accessControl.ts`, abilities in `UI/hooks/abilities/responseActionAbilities.ts`, and the shared page predicate in `UI/utils/pageAccess.ts`, with tests
- [X] T049 [P] [US1] Add MSW handlers in `UI/mocks/server/handlers/responseActions.ts`, registered in `UI/mocks/server/all-handlers.ts`, and factories in `UI/mocks/responseActions.ts` (depends on T047)
- [X] T050 [US1] Add the library list page with delete and its "used by" conflict in `UI/response-actions/ResponseActionsPage.tsx`, and the library and editor routes in `public/app/features/alerting/routes.tsx`, with tests (depends on T048, T049)
- [X] T051 [US1] Build the action editor for HTTP actions in `UI/response-actions/ActionEditor.tsx` with `react-hook-form`: method, URL, headers with "Configured" and **Reset**, body, status codes, timeout, allowed hosts, retries, inputs, re-entry of secrets when the destination changes, and a hint about secrets in non-secure fields. Tests in `ActionEditor.test.tsx` (depends on T050)
- [X] T052 [US1] Add the **Test** panel in `UI/response-actions/TestActionDrawer.tsx`: sample data or an alert instance, progress, and the result through a reusable `UI/response-actions/RunDetails.tsx` that shows all content as inert text (depends on T051)
- [X] T053 [US1] Add the **Response actions** step in `UI/components/rule-editor/ResponseActionsStep.tsx` and to `UI/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`, for Grafana-managed alerting rules only: pick actions, inputs, mode, run on resolve, and the note about silences and mute timings. Tests alongside (depends on T047)
- [X] T054 [US1] Carry attachments through `UI/utils/rule-form.ts`, `UI/types/rule-form.ts`, `public/app/types/unified-alerting-dto.ts`, `UI/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts`, duplicate, `ModifyExportRuleForm.tsx`, and `UI/components/rule-viewer/tabs/version-history/versions-utils.tsx`, and show them in `UI/components/rule-viewer/Details.tsx`. Extend the existing tests (depends on T053)

**Checkpoint**: Quickstart scenarios 1 and 2 pass. This is the MVP

---

## Phase 4: User Story 2 - See exactly what ran and debug it (Priority: P1)

**Goal**: Anyone who can read the rule sees what ran, who triggered it, what was sent and what came back

**Independent Test**: Trigger one successful and one failing run; a Viewer with access sees both, one without access sees neither, and no secret appears (quickstart scenario 3)

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Curl tests in `RA/httpaction/curl_test.go`: fuzz with a real POSIX shell so that hostile values never leave their argument; placeholders for redacted values; multi-line bodies
- [X] T056 [P] [US2] Run list tests in `pkg/tests/api/alerting/api_response_action_runs_test.go`: visibility per folder and after moving or deleting a rule, tests by other users, filters, and cursors that do not reveal hidden runs
- [X] T057 [P] [US2] Retention tests in `RA/maintenance_test.go`: only final runs are deleted, together with their approvals, in batches, with several replicas at once

### Backend

- [X] T058 [P] [US2] Implement `RA/httpaction/curl.go` from the redacted record (FR-060)
- [X] T059 [US2] Add the filtered, cursor-paged list to `NG/store/response_actions_runs.go`, joining the rule's current folder and applying access in the query, and `GET /api/v1/response-action-runs` in `NG/api/tooling/definitions/response_actions.go` and `NG/api/api_response_actions.go` (depends on T045)
- [X] T060 [US2] Return approvals, `curl` and what the caller can do from the run endpoint in `NG/api/api_response_actions.go` (depends on T058)
- [X] T061 [US2] Add hourly deletion of final runs, approvals and resolved episodes to `RA/maintenance.go`, following the Retention section of data-model.md (FR-061)
- [X] T062 [US2] Record run metrics and the single info log line when a run ends, in `RA/executor.go` and every other path to a final state, exactly as in contracts/configuration.md, with a test that no content is logged (FR-067)
- [X] T063 [US2] Run `make -C pkg/services/ngalert/api/tooling all` and `make swagger-gen`, and commit the regenerated specifications (depends on T059, T060)

### Frontend (F1, separate pull request)

- [X] T064 [US2] Regenerate the client with `pnpm generate-apis` and extend `UI/api/responseActionsApi.ts` and `UI/mocks/server/handlers/responseActions.ts` with the run list (depends on T063)
- [X] T065 [P] [US2] Build the run page in `UI/response-actions/RunPage.tsx` with its route: 2-second refresh until the run ends, request, attempts, response, error, **Copy as curl**, state as icon and text, live region, and "not found" for hidden runs. Test that markup in a response stays text (depends on T064)
- [X] T066 [P] [US2] Build the shared runs table in `UI/response-actions/RunsTable.tsx` with filters for rule, action and state, and use it in the library's **Runs** tab in `ResponseActionsPage.tsx` (depends on T064)
- [X] T067 [US2] Add the **Runs** tab to the rule page in `UI/components/rule-viewer/tabs/Runs.tsx`, `RuleViewer.tsx` and `activeTab.ts`, and the last run status in `Details.tsx` (depends on T066)
- [X] T068 [US2] Merge runs into the instance timeline by time in `UI/components/rules/state-history/LokiStateHistory.tsx`, `StateHistory.tsx` and `UI/triage/instance-details/InstanceTimeline.tsx`, through a shared `UI/response-actions/useResponseTimeline.ts` (R16; depends on T064)

**Checkpoint**: Stories 1 and 2 work independently, and automatic runs can be audited

---

## Phase 5: User Story 3 - Acknowledge or silence from chat without a Grafana login (Priority: P1)

**Goal**: Buttons in notifications that acknowledge or silence exactly one alert, after confirmation and without a login

**Independent Test**: Open a button's link without a session, confirm, and verify the silence; then alter each part of the link and verify that it is refused (quickstart scenario 4)

**External dependency**: T085 needs a release of `github.com/grafana/alerting` with T069 and T070. Start those with Phase 1. Every other task here can be finished and tested with links from a test helper (R13).

### Library change (L1, pull request in `github.com/grafana/alerting`)

- [ ] T069 [US3] In `github.com/grafana/alerting`, add `ResponseLink`, `ResponseLinkProvider` and `MessageObserver` in `receivers/`, the option on `GrafanaAlertmanagerOpts` and `NotifierOpts`, and `ExtendedAlert.ResponseLinks`, as in contracts/alerting-library.md. Without a provider, output stays byte-for-byte the same
- [ ] T070 [US3] In `github.com/grafana/alerting`, render the links in the Slack v1, Teams v1, email v1 and webhook v1 receivers under `receivers/` with their size limits and fallbacks, report sent Slack messages, and remove link URLs from debug logs, with the tests that contract requires (depends on T069)

### Tests for User Story 3 ⚠️

- [X] T071 [P] [US3] Token tests in `RA/links/token_test.go`: any changed, added, removed or duplicated element is refused; expiry; another org's key; rotation across the whole validity; URL length limit (SC-007)
- [X] T072 [P] [US3] `TestIntegrationResponseLinks` in `NG/store/response_links_integration_test.go`: racing creation of the month's key, and simultaneous confirmations giving one event and one silence
- [X] T073 [P] [US3] Endpoint tests in `pkg/tests/api/alerting/api_response_links_test.go`: opening and preview change nothing, confirm works without a session, repeat returns the existing silence, disabled, expired, deleted rule, resolved alert, `429`, query strings and unknown fields refused, security headers, verified name only for a session in the link's org, and no token in logs at debug level

### Backend: links and confirmation (B5)

- [X] T074 [US3] Implement per-org monthly keys in `RA/links/keys.go` and `NG/store/response_links.go`: `data-model.md` `Link key.kid` and `Link key.secret`, creation race settled by the unique key, and `Link key.delete_after_ms` as in R11
- [X] T075 [US3] Implement tokens in `RA/links/token.go`: every field in data-model.md section "Response link (not stored)", including `data-model.md` `Response link.v`, `Response link.kid`, `Response link.org`, `Response link.rule`, `Response link.guid`, `Response link.inst`, `Response link.title`, `Response link.start`, `Response link.iat`, `Response link.comment`, `Response link.intg`, `Response link.op`, `Response link.exp`, `Response link.dur`, `Response link.scope` and `Response link.match`; HMAC with a purpose prefix, constant-time comparison, and strict decoding (R11; depends on T074)
- [X] T076 [US3] Implement the link policy in `RA/links/policy.go`, used both when issuing and when confirming: scopes, operator's maximum duration, and the matcher rules of FR-049; build exact instance matchers with the rule UID in place of `alertname` and `grafana_folder`
- [X] T077 [US3] Implement the event store in `NG/store/response_actions_events.go`: insert as the claim on `data-model.md` `Timeline event.active_key`, clearing ended ones, `Timeline event.actor_verified`, `Timeline event.origin` and the nullable silence columns
- [X] T078 [US3] Implement confirmation in `RA/links/confirm.go`: repeat every check, claim the event, create the silence through `MultiOrgAlertmanager.CreateSilence` with the `createdBy` text from R15, treat a silence not yet found as active for its first 60 seconds, and release the claim if creation fails. Count uses with the link metric (depends on T075, T076, T077)
- [X] T079 [US3] Add the org switch `data-model.md` `Org setting.response_links_disabled` to `NG/models/admin_configuration.go`, `NG/store/admin_configuration.go` (deleting the configuration keeps it), `NG/api/api_configuration.go` and `NG/api/tooling/definitions/admin.go` as `responseLinksEnabled`, absent meaning unchanged. Check it on every issue, preview and confirmation (FR-054)
- [X] T080 [US3] Serve the confirmation page in `RA/links/page.go` and `RA/links/page.tmpl.html`: static, nonce-protected inline script, fragment removed from the address bar, text set only as text, and the headers in R12. Follow contracts/ui.md section "Response link page"
- [X] T081 [US3] Register `GET /alerting/respond` and the preview and confirm endpoints in `NG/api/api_response_links.go` and `NG/api/api.go`, before the app's catch-all route and without requiring sign-in. Include the body limit, strict JSON, uniform `invalid` answer, `continueUrl` for expired links, and rate limits per client, token and replica in `RA/links/ratelimit.go` (R12, FR-055; depends on T078, T079, T080)
- [X] T082 [US3] Add `GET` and `POST /api/v1/response-events` in `NG/api/tooling/definitions/response_actions.go` and `NG/api/api_response_actions.go`: read as for runs, acknowledge for signed-in users only. Regenerate with `make swagger-gen` (depends on T077)
- [X] T083 [US3] Extend `RA/maintenance.go` with retention of events, sent messages and link keys as in data-model.md, never deleting a key that can still verify an unexpired link

### Backend: buttons in messages (B6)

- [X] T084 [US3] Add the private annotation `__alert_instance_ref__` in `StateToPostableAlert` in `NG/state/compat.go`, and test that it appears in no rendered notification or Alertmanager API response (R14)
- [ ] T085 [US3] Update `github.com/grafana/alerting` in `go.mod` to the release with T069 and T070, and run `make update-workspace`. **Blocked until that release exists**
- [ ] T086 [US3] Implement `RA/links/provider.go`: default acknowledge and silence links for rules with attachments, order and maximum from R14, 30-second rule cache, 2-second timeout, and any error meaning no buttons. Pass it to the library in `NG/notifier/alertmanager.go` and `NG/notifier/multiorg_alertmanager.go`; use the sample provider for previews and contact point tests in `NG/notifier/templates.go` and `NG/notifier/testreceivers.go` (depends on T075, T076, T084, T085)
- [X] T087 [US3] Render the buttons in `emails/templates/ng_alert_notification.mjml` and `emails/templates/ng_alert_notification.txt`, rebuild `public/emails/`, and test hostile labels in `NG/notifier/email_test.go` (depends on T086)
- [ ] T088 [US3] Store sent Slack messages (data-model.md section "Sent message") and post the outcome in the thread as `plain_text` from `RA/notify.go`, using `chat.postMessage` with the integration's token; a failed reply never affects the confirmation (R19; depends on T078, T086)

### Frontend (F2, separate pull request)

- [X] T089 [P] [US3] Add the response links switch for org admins in `UI/components/settings/ResponseLinksSettings.tsx` and `UI/Settings.tsx`, including the note that buttons are unavailable with a remote primary Alertmanager, with tests
- [X] T090 [P] [US3] Show acknowledgements and link silences on the timeline through `UI/response-actions/useResponseTimeline.ts`, with "(unverified)" after names from links (depends on T068, T082)
- [X] T091 [US3] Add the **Acknowledge** button in `UI/triage/instance-details/InstanceDetailsDrawer.tsx`, and make it the target of expired acknowledge links. Verify that expired silence links open `UI/NewSilencePage.tsx` filled in (depends on T090)

**Checkpoint**: Quickstart scenario 4 passes. Scenarios with real chat messages need T085

---

## Phase 6: User Story 4 - Run an action on demand (Priority: P2)

**Goal**: Run a manual action from Grafana or a notification button, after checking what will run

**Independent Test**: Run a manual action as an Editor from both entry points; a Viewer cannot run it from either or through the API (quickstart scenario 5)

### Tests for User Story 4 ⚠️

- [X] T092 [P] [US4] Tests in `pkg/tests/api/alerting/api_response_action_manual_runs_test.go`: Viewer refused, edit permission only on another folder refused, action not attached or only automatic refused, instance of another rule or org refused, labels sent by the client never used as values, and simultaneous submissions with one `confirmationId` give one run

### Backend (B7)

- [X] T093 [US4] Implement preview and request in `RA/runs.go`: `alert.rules:write` on the rule's current folder, Manual attachment required, adjusted inputs, instance resolved on the server from current state or the episode snapshot (`data-model.md` `Firing episode.labels`, `Firing episode.annotations`, `Firing episode.values`), and no retries. A preview stores nothing (FR-022 to FR-024)
- [X] T094 [US4] Add the preview and create endpoints in `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/authorization.go`, and regenerate with `make swagger-gen` (depends on T093)
- [X] T095 [US4] Extend `RA/links/provider.go` with one **Run: \<action\>** link per manual action, an ordinary URL without a token, and test the order and that it carries no authority. Merge after T096, so that the target page exists (depends on T086)

### Frontend (F3, separate pull request)

- [X] T096 [US4] Regenerate the client, then add the confirmation page in `UI/response-actions/ConfirmRunPage.tsx` with its route in `public/app/features/alerting/routes.tsx`: rendered request, editable inputs, `orgId` handling, and one `confirmationId` per confirmation. Opening the page never runs anything. Tests alongside (depends on T094)
- [X] T097 [US4] Add the **Run action** menu in `UI/response-actions/RunActionMenu.tsx` (disabled with a reason for people who cannot run), used in `UI/components/rules/AlertInstancesTable.tsx` and `UI/triage/instance-details/InstanceDetailsDrawer.tsx`. It opens the page from T096. Tests alongside (depends on T096)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 7: User Story 5 - Require approval for risky actions (Priority: P2)

**Goal**: Runs of risky actions wait for enough distinct approvers, who approve exactly what will be sent

**Independent Test**: With a quorum of 2, ineligible or repeated approvals never start a run, and two simultaneous final approvals start it exactly once (quickstart scenario 6)

**Gate**: The toggle must not be enabled in any shared environment before T106 and everything it depends on are merged. T104 does not block this.

### Tests for User Story 5 ⚠️

- [X] T098 [P] [US5] `TestIntegrationResponseActionApprovals` in `NG/store/response_actions_approvals_integration_test.go`: 1,000 trials of simultaneous final approvals give one execution each; one user approving many times at once counts once; approval racing with rejection, cancellation and expiry (SC-005)
- [X] T099 [P] [US5] API tests in `pkg/tests/api/alerting/api_response_action_approvals_test.go`: every `outcome`, requester holding the permission, service accounts, API keys and anonymous users, approver who cannot read the rule, edits after the request, Editor weakening approval or using **Test** to bypass it, expiry checked at approval and at execution

### Backend (B7)

- [X] T100 [US5] Implement decisions in `NG/store/response_actions_approvals.go` as one transaction in the order given in R7, relying on the unique key of `data-model.md` `Approval.run_id` and `Approval.user_id`, and on `Run.quorum`, `Run.approvals_count` and `Run.expires_ms`. An approver may change approve to reject
- [X] T101 [US5] Implement `RA/approvals.go`: eligibility (FR-028), approve, reject and cancel, the approvals metric, and hand-over to the executor (depends on T100)
- [X] T102 [US5] Create runs as `pending_approval` for every trigger in `RA/runs.go`, with the quorum copied and, for tests, the higher of the stored and submitted quorum; refuse service accounts as requesters of such runs. In `RA/maintenance.go`, expire pending runs and cancel those of deleted rules (FR-027, FR-030, FR-032; depends on T101)
- [X] T103 [US5] Notify approvers in `RA/notify.go` through `TestIntegration` on the chosen contact point, once per run by compare-and-set on `data-model.md` `Run.approval_notified_ms`, retried by the poll, with a plain link to the run page (R18, FR-035; depends on T102)
- [X] T104 [US5] Add **Approve** and **Reject** buttons to approval notifications in `RA/links/provider.go`, recognised by a private annotation with the run UID that `RA/notify.go` adds. They open the run page with `?decision=` and carry no authority. Until this is merged, the plain link from T103 is used (depends on T086, T103)
- [X] T105 [US5] Add the approve, reject and cancel endpoints in `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/authorization.go`, and regenerate with `make swagger-gen` (depends on T101, T102)
- [X] T106 [US5] Accept approval settings in `RA/service.go`: remove the refusal from T029, validate `data-model.md` `Action.requires_approval`, `Action.approval_quorum` and `Action.approval_receiver_uid`, and require `alert.actions:approve` to weaken approval from every interface (FR-034). **Merge last in this group** (depends on T100, T101, T102, T105)

### Frontend (F3, separate pull request)

- [X] T107 [P] [US5] Add the approval section to `UI/response-actions/ActionEditor.tsx`: requirement, quorum, contact point, the hint when none is chosen, and controls that cannot weaken approval without the permission, with tests (depends on T106)
- [X] T108 [P] [US5] Add **Approve**, **Reject** and **Cancel**, approvals so far, and quorum to `UI/response-actions/RunPage.tsx`, with the message for each `outcome`. `?decision=` only highlights a button and never submits, with tests (depends on T105)

**Checkpoint**: Quickstart scenario 6 passes. The feature may be enabled in shared environments

---

## Phase 8: User Story 6 - Act inside Grafana (Priority: P2)

**Goal**: Built-in Grafana actions and admin-only API requests that do not depend on their author's account

**Independent Test**: Built-in actions still work after their author is removed and affect only the rule that fired; an Editor cannot create, change or test an API request action (quickstart scenario 7)

### Tests for User Story 6 ⚠️

- [X] T109 [P] [US6] Tests in `RA/grafanaaction/grafanaaction_test.go` and `pkg/tests/api/alerting/api_response_action_grafana_test.go`: deleted author, only the firing rule affected, silence limited to the rule, provisioned rule, API request blocked for every family in FR-041 even if the account was granted it, path tricks and organisation switching, account with the Admin role refused, Editor refused on every interface

### Backend (B8)

- [X] T110 [US6] Implement the per-org service account in `RA/grafanaaction/identity.go`: created on first use with role `None`, permissions from contracts/configuration.md through `SaveExternalServiceRole`, creation race, and refusal if it holds Admin (R17, FR-037, FR-038)
- [X] T111 [US6] Implement `create_silence`, `add_annotation` and `pause_rule` in `RA/grafanaaction/operations.go`, with rule and instance taken only from the run; dispatch by type in `RA/executor.go`; and remove the refusal of type `grafana` from T029, keeping it for `api_request` until T113. Validate per operation as in `data-model.md` `Action.settings` (FR-039; depends on T110)
- [X] T112 [US6] Add the in-process `authn` client in `pkg/services/authn/clients/alerting_actions.go` and `pkg/services/authn/authnimpl/registration.go`: the identity comes only from the Go request context and is limited by `RestrictedActions` to the allow-list in R17. Test that no network request can obtain it
- [X] T113 [US6] Implement `api_request` in `RA/grafanaaction/api_request.go`: path cleaning and deny-list, removal of organisation-switching headers and parameters, dispatch through the handler exposed in `pkg/api/http_server.go`, and bounded, redacted response recording. Require org role Admin in `RA/service.go` to create, change, delete or test, judged on stored and new definition (FR-040, FR-041; depends on T110, T112)

### Frontend (F4, separate pull request)

- [X] T114 [US6] Add the Grafana action type and the settings of each operation to `UI/response-actions/ActionEditor.tsx` and `UI/response-actions/GrafanaActionFields.tsx`, with *Grafana API request* disabled and explained for people who are not org admins, with tests (depends on T111, T113)

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 9: User Story 7 - Offer the right buttons for each team (Priority: P3)

**Goal**: Template authors add their own response links

**Independent Test**: Add a custom silence button to a template, preview it, send a notification, and confirm that the silence has exactly the template's matchers and duration

- [ ] T115 [US7] In `github.com/grafana/alerting`, add the `responseLink` template function in `templates/` as in contracts/alerting-library.md, with tests for argument errors in previews and in real notifications. Prefer the same release as T070, so that T085 covers both; otherwise update `go.mod` again (depends on T069)
- [X] T116 [P] [US7] Write tests in `RA/links/provider_test.go`, before T117: labels scope, missing label giving no link while the rest is delivered, matcher that can match an empty value, matcher not matching the alert, duration above the maximum, any Grafana-managed rule, and org switch off
- [ ] T117 [US7] Implement `BuildLink` in `RA/links/provider.go` on top of the policy from T076 (FR-049, FR-050; depends on T086, T115)
- [ ] T118 [US7] Report `responseLink` errors with the template results and return only sample links in the preview in `NG/notifier/templates.go`, with tests in `NG/notifier/templates_test.go` (depends on T117)
- [ ] T119 [P] [US7] In a frontend pull request, add `responseLink` to `UI/components/receivers/editor/templateDataSuggestions.ts` and `UI/components/receivers/editor/snippets.ts`, and mark sample links in `UI/components/receivers/TemplatePreview.tsx`, with tests

**Checkpoint**: A custom button creates exactly the silence its template describes

---

## Phase 10: User Story 8 - Govern and provision response actions (Priority: P3)

**Goal**: Operators limit destinations, volume and retention; teams manage actions and attachments as code. The limits themselves are enforced from Story 1 onwards; this phase proves them and adds provisioning

**Independent Test**: Change each setting and confirm its effect; provision an action and an attached rule from files and through the API, with the same validation as in the UI (quickstart scenario 8)

### Tests for User Story 8 ⚠️

- [X] T120 [P] [US8] Governance tests in `pkg/tests/api/alerting/api_response_actions_governance_test.go`: default block list directly, by name and by redirect; the cap leaving evaluation and notifications unaffected; retention; turning the feature off and on with pending runs and with definitions preserved (quickstart scenario 10)
- [X] T121 [P] [US8] File provisioning tests with fixtures in `pkg/services/provisioning/alerting/testdata/response_actions/` and `pkg/services/provisioning/alerting/response_actions_provisioner_test.go`: create, update, delete, order relative to rules, `$ENV` values, absent attachments, and the same refusals as the API

### Backend (B9)

- [X] T122 [US8] Add provenance with resource type `responseAction` in `NG/models/response_actions.go` and `RA/service.go`, and `X-Disable-Provenance` in `NG/api/api_response_actions.go`
- [X] T123 [US8] Implement file provisioning in `pkg/services/provisioning/alerting/response_actions_types.go` and `response_actions_provisioner.go`, wired in `config_reader.go`, `types.go`, `provisioner.go` and `pkg/services/provisioning/provisioning.go`: actions before rule groups, deletions after them. Add attachments to `rules_types.go`, with absent meaning unchanged (depends on T122)
- [X] T124 [US8] Add `GET /api/v1/response-actions/export` in YAML, JSON and HCL without secure values, in `NG/api/tooling/definitions/response_actions.go` and `NG/api/api_response_actions.go`, and regenerate with `make swagger-gen`
- [X] T125 [P] [US8] Report the usage statistics in contracts/configuration.md from `RA/usage_stats.go`, with counts queried in `NG/store/response_actions.go`, and tests (FR-068)

### Frontend (separate pull request)

- [X] T126 [US8] Show provisioned actions as read-only and add export in `UI/response-actions/ResponseActionsPage.tsx` and `UI/response-actions/ActionEditor.tsx`, with tests (depends on T122, T124)

**Checkpoint**: Quickstart scenarios 8 and 10 pass

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, and proof across all stories

- [X] T127 [P] Write the user guide in `docs/sources/alerting/alerting-rules/response-actions.md`, following `docs/AGENTS.md`: actions, attachments, approvals, links and who can use them, a working template example, silenced alerts still triggering actions, no forward proxy support, and no buttons with a remote primary Alertmanager (FR-069)
- [X] T128 [P] Write recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes in `docs/sources/alerting/examples/response-action-recipes.md`, including the run ID for detecting duplicates
- [X] T129 [P] Document settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, roles in `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md` and `docs/sources/alerting/set-up/configure-rbac/access-roles/index.md`, and file provisioning in `docs/sources/administration/provisioning/index.md`
- [X] T130 [P] Add a secret leakage test in `pkg/tests/api/alerting/api_response_actions_secrets_test.go`: one marked secret through every flow, including an echoing destination, must not appear in any response, export, debug log or unencrypted column (SC-006)
- [X] T131 [P] Add selectors to `packages/grafana-e2e-selectors/` where needed, and `e2e-playwright/alerting-suite/response-actions.spec.ts`: create, test, attach, fire and inspect; silence from a link without a session; approve with two users
- [X] T132 Test three replicas with `devenv/docker/ha-test-unified-alerting/` as in quickstart scenario 2, including killing the replica that executes a run, and record the result in the pull request (SC-001, SC-002)
- [X] T133 Compare evaluation and notification times as in quickstart scenario 9, and fix any difference above 5% in `RA/observer.go` or `RA/executor.go` (SC-008)
- [X] T134 [P] Extract strings with `make i18n-extract`, then check accessible names, keyboard use and live regions on the new pages in `UI/response-actions/` and on the response link page
- [X] T135 Review the change for security with the "Where each risk is controlled" table in `specs/001-alert-response-actions/plan.md` as the checklist, and fix the findings
- [X] T136 Run every generator twice and all checks in `specs/001-alert-response-actions/quickstart.md`, including `make lint-go`, `pnpm lint` and `pnpm typecheck`, and walk through its 10 scenarios
- [ ] T137 Take the open items under "Confirmations wanted" in `specs/001-alert-response-actions/research.md` to their owners, above all the metric names of PRD §12, before the toggle is enabled by default. **Needs a person**

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─> Foundational ─> US1 ─┬─> US2 ───────────────┐
                              ├─> US3 (links) ─> US7 ┤
                              ├─> US4 ─> US5         ├─> Polish
                              ├─> US6                │
                              └─> US8 ───────────────┘
grafana/alerting (T069, T070, T115) ─ release ─> T085 ─> buttons in messages
```

- **Setup and Foundational** block everything. T069 and T070 can start on the first day.
- **US1** contains the library, attachments and executor that the others use.

### User Story Dependencies

| Story | Needs | Notes |
|---|---|---|
| US1 (P1) | Foundational | None on other stories |
| US2 (P1) | US1 | Runs must exist to be shown |
| US3 (P1) | Foundational; US1 for attachments (T028) | Links, page and confirmation (T071 to T083) need only Foundational. T090 reuses the timeline from T068. T086 to T088 wait for T085 |
| US4 (P2) | US1; T065 for showing the result | Buttons in messages wait for T086 |
| US5 (P2) | US1; T065 for the run page | Works for automatic and test runs without US4 |
| US6 (P2) | US1 | Independent of US2 to US5 |
| US7 (P3) | US3 | Needs T115 released |
| US8 (P3) | US1 | T121 and T123 cover approval and Grafana settings once US5 and US6 are merged |

### Within Each User Story

- Tests first, then store, service, API and frontend
- The backend pull request is merged before the frontend one, which needs the regenerated client
- Files changed by several stories, and therefore not to be edited in parallel: `RA/service.go`, `RA/runs.go`, `RA/maintenance.go`, `RA/links/provider.go`, `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go`, `UI/response-actions/ActionEditor.tsx`

### Parallel Opportunities

- **Foundational**: T005, T007 and T011 together; then T006; T009 and T010 after T008
- **US1**: all tests (T013 to T021); T022, T023 and T025; the rule surfaces T031 to T035
- **After US1**: US2, US3, US4 and US6 can be worked on by different people, subject to the shared files above
- **Polish**: T127 to T131 and T134

---

## Parallel Example: User Story 1

```bash
# Tests first, all in different files:
Task: "T013 Rendering tests in RA/render/render_test.go"
Task: "T014 Destination policy and client tests in RA/httpaction/"
Task: "T015 Redaction tests in RA/httpaction/redact_test.go"
Task: "T017 Observer tests in RA/observer_test.go"

# Then the independent building blocks:
Task: "T022 Implement RA/render/"
Task: "T023 Implement RA/httpaction/policy.go"
Task: "T025 Implement RA/httpaction/redact.go"

# After T030, the rule surfaces:
Task: "T031 Ruler API"
Task: "T032 Provisioning API"
Task: "T033 rules.alerting.grafana.app"
```

## Parallel Example: Other Stories

```bash
# US2: T055, T056 and T057; later T065 and T066
# US3: T069 in grafana/alerting next to T071, T072 and T073; later T089 and T090
# US4: T092 next to the backend work of another story
# US5: T098 and T099; later T107 and T108
# US6: T109 next to T110
# US7: T116 and T119
# US8: T120, T121 and T125
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational.
2. Complete User Story 1, then **stop and validate** with quickstart scenarios 1 and 2.
3. Demonstrate it in a development environment only. US2 should follow before anyone relies on it, because automatic changes need a visible record.

### Incremental Delivery

1. US1 and US2: automatic HTTP actions with a full record
2. US3: links and confirmation page; buttons as soon as the library is released
3. US4 and US5: manual runs and approvals. **Only now may the toggle be enabled in shared environments**
4. US6, US7 and US8 in any order that respects the table above
5. Polish, then the preview

### Decisions made while generating these tasks

Nobody was available to answer questions. These choices fill gaps in the design documents:

- **Settings that are not enforced yet are refused.** The plan asks for this for approvals. T029 applies the same rule to Grafana actions until US6.
- **Enforcement comes with US1, not US8.** Destination rules, the run cap, "absent means unchanged" and refusal to delete an attached action are unsafe to postpone. US8 adds provisioning and proves the rest.
- **Reading a single run is part of US1**, because **Test** returns a run UID and must show its result. Lists, history and curl are in US2.
- **Run buttons are added in US4 (T095)**, so that no message links to a page that does not exist yet.
- **Approve and Reject buttons** (T104) come from the same link provider, which recognises approval notifications by a private annotation that Grafana adds to them. The contract for the library does not need to change.
- **The generated frontend client** is imported from `app/api/clients/legacy`, which is what existing code uses, not from the path named in research R2.
- **HA tests** use `devenv/docker/ha-test-unified-alerting/`, which is the alerting setup; quickstart names the more general `ha_test`.

### Implementation record

**Open tasks.** T069, T070 and T115 are changes to `github.com/grafana/alerting`, which is another repository. T085 needs a release of it, and T119 would offer a template function that does not exist before that release. T137 needs a person. Everything on Grafana's side that does not need the library is in place:

- **T086, T088, T117, T118 are partly done.** The link provider, the thread replies and `BuildLink` exist and are tested in `RA/`, behind the interfaces in `RA/links/contract.go`. What is missing is passing them to the Slack, Teams and webhook receivers and to the templates. Until then only emails have buttons.

**Decisions**

- Approval race tests (T098) are in `NG/store/response_actions_integration_test.go`, together with the other store tests.
- A timeout counts as a network error for the retries of FR-015.
- A rule that does not exist, or that the user cannot read, gives the same `404` everywhere.
- While the feature is off, response actions in provisioning files are still applied, with a warning. An invalid action, or deleting an attached one, stops provisioning with an error.
- No selectors were added to `packages/grafana-e2e-selectors/` (T131), because everything the tests use has an accessible name.
- The shared end-to-end server does not evaluate rules. The two tests that need firing alerts run only with `GF_UNIFIED_ALERTING_EXECUTE_ALERTS=true`, which has to be set for Grafana and for Playwright.
- `make swagger-gen` changes unrelated parts of the specifications with the current tool versions. Only the additions of this feature were kept.
- `make gen-apps` also creates `zz_generated.openapi.go` in `apps/preferences`, which breaks the build. It is not part of this change.

**Measurements**

- Three replicas (T132, local processes with one MySQL database): 1,000 firing instances gave 1,000 requests and 1,000 runs. After the executing replica was killed, its run was *Failed*, "interrupted", after 162 seconds and was not sent again.
- 500 rules every 10 seconds with destinations that never answer (T133): evaluation 2.008 ms with the feature and 1.997 ms without (+0.6%), notifications 523.6 ms and 516.2 ms (+1.4%).

**For the reviewers**: this adds database tables and columns. `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was regenerated by a coding agent, and upstream asks that a person decides about that.

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate the story alone
- When a task and a design document disagree, the design document wins, except for the decisions listed above
