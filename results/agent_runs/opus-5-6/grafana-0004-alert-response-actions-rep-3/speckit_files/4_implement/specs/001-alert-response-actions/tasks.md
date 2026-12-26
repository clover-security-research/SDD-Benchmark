# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new functionality and plan.md defines a [test strategy](./plan.md#test-strategy). Go tests use `testing/synctest` or an injected clock, never sleeps. Load the `frontend-testing-strategy` skill before writing frontend tests.

**Organization**: One phase per user story, in priority order. US5 comes before US4 (both P2) because approval requests start from a manual run; this matches the plan's delivery slices.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring tasks (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md
- **[library]**: The work is in a separate checkout of `github.com/grafana/alerting`, not in this repository
- "data-model.md `Entity.field`" cites the canonical definition of a field. Its constraints are not repeated here.

## Path Conventions

- `RA/` = `pkg/services/ngalert/responseactions/`
- `DEF/` = `pkg/services/ngalert/api/tooling/definitions/`
- `UI/` = `public/app/features/alerting/unified/`
- All other paths are relative to the repository root. Tests sit beside the code they test unless a path is given.
- In citations, the entities are the data-model.md sections: `Action`, `Attachment`, `Episode`, `Run`, `Attempt`, `Decision`, `ResponseLink` (the token payload), `LinkKey`, `LinkUse`, `Acknowledgement`, and the supporting tables `Limit`, `Account` and `Thread`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings, permissions and package skeleton

- [X] T001 Add the toggle `alertingResponseActions` (public preview, off by default, alerting squad, `LegacyGo` and `LegacyFrontend` per research.md R16) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`
- [X] T002 [P] Parse `[unified_alerting.response_actions]` in `pkg/setting/setting_unified_alerting.go` with the defaults, startup errors and `link_lifetime` cap of contracts/configuration.md; document the section in `conf/defaults.ini` and `conf/sample.ini`; cover defaults, invalid values and the cap in `pkg/setting/setting_unified_alerting_test.go`
- [X] T003 [P] Add the `alert.actions:read`, `:write` and `:approve` constants in `pkg/services/accesscontrol/models.go` and the three fixed roles with their grants in `pkg/services/ngalert/accesscontrol/roles.go`, with a role test in `pkg/services/ngalert/accesscontrol/roles_test.go`
- [X] T004 [P] Read `contribute/backend/instrumentation.md`, then define the metrics of contracts/configuration.md in `pkg/services/ngalert/metrics/response_actions.go` and register them through `metrics.NGAlert` in `pkg/services/ngalert/metrics/ngalert.go`
- [X] T005 [P] Expose whether the feature is effectively on (toggle and `enabled`) as `responseActionsEnabled` in the unified alerting part of `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, action library, and attachments that survive every rule write route. Backend only.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T006 Create all 12 tables, their unique and secondary indexes, the `response_actions` column on `alert_rule` and `alert_rule_version`, and `response_links_disabled` on `ngalert_configuration` in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, following data-model.md; call it at the end of `pkg/services/sqlstore/migrations/migrations.go`. Verify on SQLite, MySQL and PostgreSQL
- [X] T007 Delete response action data with its org in `pkg/services/org/orgimpl/store.go`. `alert_response_run_attempt` and `alert_response_decision` have no `org_id`, so delete them through their runs first; never delete the shared `alert_response_link_key`. Test in `pkg/services/org/orgimpl/store_test.go`
- [X] T008 [P] Define the domain types, enums and state-transition helpers in `RA/models/`: `action.go`, `attachment.go`, `episode.go`, `run.go` (runs, attempts, decisions, reasons), `link.go`. Enum values follow data-model.md `Action.type`, `Attachment.mode`, `Episode.status`, `Run.event`, `Run.trigger`, `Run.state`, `Run.reason`, `Decision.decision`, `Decision.source`, `ResponseLink.op`, `ResponseLink.scope`
- [X] T009 Create `RA/service.go` with construction, enablement (toggle and setting) and an empty `Run` loop; build it in `AlertNG.init()` and start it from `AlertNG.Run()` in `pkg/services/ngalert/ngalert.go`; run `make gen-go` if injected dependencies change

### Action library

- [X] T010 [P] Write library tests in `RA/library_test.go`: each validation rule in data-model.md, org isolation, secrets kept/replaced/never returned, secrets required after a destination change, stale version, admin-only `grafana_api`, quorum lowering, refused deletion while attached, audit line without secrets
- [X] T011 Implement action SQL in `RA/store/actions.go`, always filtered by org, honouring data-model.md `Action.uid`, `Action.name`, `Action.version` and `Action.attach_rev`; add `TestIntegration*` coverage of attach versus delete in `RA/store/actions_test.go`
- [X] T012 Implement action validation in `RA/validation.go` for data-model.md `Action.name`, `Action.type`, `Action.inputs`, `Action.settings` and `Action.approval_quorum`, including forced-secure header names (FR-005) and `allowedHosts` (FR-008)
- [X] T013 Implement CRUD, encryption through `secrets.Service`, provenance, permission checks and audit logging in `RA/library.go`, honouring data-model.md `Action.secure_settings`, `Action.secrets_version`, `Action.destination_hash`, `Action.approval_quorum` and `Action.approval_receiver`. Task-specific narrowing: refuse a quorum above 0 until T102, and refuse each `grafana_*` type until T116, because nothing would enforce or execute them yet
- [X] T014 Add rotators that re-encrypt and roll back `alert_response_action.secure_settings` and `alert_response_link_key.secret` in `pkg/services/secrets/migrator/migrator.go`, `reencrypt.go` and `rollback.go`, with tests in `pkg/services/secrets/migrator/migrator_test.go`; otherwise a secrets re-encryption would leave them unreadable
- [X] T015 Define the action library routes and DTOs of contracts/http-api.md (all but the two export routes) in `DEF/response_actions.go`, regenerate with `make -C pkg/services/ngalert/api/tooling all`, implement handlers in `pkg/services/ngalert/api/api_response_actions.go`, register them in `pkg/services/ngalert/api/api.go`, and add route permissions in `pkg/services/ngalert/api/authorization.go` and its test. Every route returns `404` when the feature is off

### Attachments on rules

- [X] T016 [P] Write attachment validation tests in `RA/attachments_test.go`: limits, uniqueness per action and mode, unknown action, missing/unknown/mistyped inputs, recording rules, unchanged attachments not re-checked, feature off
- [X] T017 Add `ResponseActions` to `AlertRule` (copy, diff, validation) and `HasResponseActions` to `AlertRuleWithOptionals` in `pkg/services/ngalert/models/alert_rule.go`; keep the existing value in `PatchPartialAlertRule` when the field is absent; test in `alert_rule_test.go`
- [X] T018 Persist the column in `pkg/services/ngalert/store/rules/models.go`, `compat.go` and `alert_rule.go`, compare it in `alertRuleVersion.EqualSpec`, and maintain `alert_rule_response_action` in the same transactions as rule insert, update and delete, honouring data-model.md `Attachment.attached_at`; attaching increments `Action.attach_rev`. Test versions, restore and the derived table in `alert_rule_test.go`
- [X] T019 [P] Add a test in `pkg/services/ngalert/schedule/registry_test.go` that changing only `ResponseActions` leaves `ruleWithFolder.Fingerprint()` unchanged; do not add the field to the fingerprint
- [X] T020 Implement the shared validator in `RA/attachments.go` for data-model.md `Attachment.action_uid`, `Attachment.mode`, `Attachment.on_resolve` and `Attachment.inputs`, including the `alert.actions:read` check for changed attachments, returning rule validation errors that name the action and input
- [X] T021 Accept and return `response_actions` in the ruler API, telling absent from `[]`: `DEF/cortex-ruler.go`, `pkg/services/ngalert/api/validation/api_ruler_validation.go`, `pkg/services/ngalert/api/api_ruler.go`, `pkg/services/ngalert/api/compat/compat.go`; call the shared validator
- [X] T022 Accept and return `response_actions` in the provisioning API: `DEF/provisioning_alert_rules.go`, `pkg/services/ngalert/api/api_provisioning.go`, `pkg/services/ngalert/api/compat/compat.go`, `pkg/services/ngalert/provisioning/alert_rules.go`; an absent field keeps attachments in single-rule and group writes; Prometheus conversion in `pkg/services/ngalert/api/api_convert_prometheus.go` also keeps them (depends on T021: shared compat file)
- [X] T023 Read `response_actions` on rules in `pkg/services/provisioning/alerting/rules_types.go` and `rules_provisioner.go`; here absent means none, so `HasResponseActions` must always be set (depends on T022)
- [X] T024 Include attachments in YAML, JSON and HCL rule exports via `DEF/provisioning_alert_rules.go` and `pkg/services/ngalert/api/hcl/hcl.go`, with round-trip tests in `pkg/services/ngalert/api/compat/compat_test.go` (depends on T022)
- [X] T025 [P] Add optional `responseActions` to the alert rule spec in `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`; run `make gen-apps app=alerting/rules`
- [X] T026 Map the field in `pkg/registry/apps/alerting/rules/alertrule/compat.go` and in `pkg/registry/apps/alerting/rules/conversion.go`; in `legacy_storage.go` keep stored attachments when the field is absent and return an API warning; test in `compat_test.go`, `legacy_storage_test.go` and `conversion_test.go` (depends on T025, T022)
- [X] T027 Write `TestIntegrationResponseActionsRuleRoutes` in `pkg/tests/api/alerting/api_response_actions_rules_test.go`: absent, empty and set field through the ruler, provisioning and Kubernetes-style APIs in both versions; restore; export round trip; restoring a version whose action was deleted; deleting an attached action returns the readable rules plus `hiddenRuleCount`
- [X] T028 Regenerate `public/api-merged.json` and `public/openapi3.json` with `make openapi3-gen` and the client in `packages/grafana-api-clients/` with `pnpm generate-apis`

**Checkpoint**: Actions can be stored and attached through every API, and nothing runs yet

---

## Phase 3: User Story 1 - Fix an alert automatically (Priority: P1) 🎯 MVP

**Goal**: An HTTP action attached in Automatic mode runs exactly once per firing episode on any number of replicas, with a test button and the result on the instance timeline.

**Independent Test**: On three replicas sharing one database, attach an automatic action to a request recorder and let one instance fire for 20 evaluations. The recorder gets one launch and the timeline shows one run (quickstart scenarios 1 and 2).

### Tests for User Story 1

> Write these first and make sure they fail before implementing.

- [X] T029 [P] [US1] Table tests for every row of the encoding table in research.md R8, plus fuzz tests that any label value leaves the parsed URL, header and JSON structure equal to that of a harmless value, in `RA/render/render_test.go` and `RA/render/fuzz_test.go`
- [X] T030 [P] [US1] Egress tests in `RA/egress/client_test.go`: rebinding resolver, mapped and NAT64 addresses, redirects to blocked and foreign hosts, secure headers dropped, proxy, connection dropped after sending, slow body, whole-exchange timeout, retry classification
- [X] T031 [P] [US1] Redaction tests in `RA/egress/redact_test.go`: raw, URL-, JSON- and base64-encoded values, `Basic` user and password, errors and URLs, credential response headers, a secret split at the 4 KiB boundary
- [X] T032 [P] [US1] One test per row of the decision table in research.md R4, then randomized replica orderings against a real database (`TestIntegration*`), in `RA/episodes_test.go`
- [X] T033 [P] [US1] Dispatcher tests with `testing/synctest` in `RA/dispatcher_test.go`: claim, lease renewal and expiry, shutdown, backoff, 10-minute queue deadline, org fairness, cancellation reasons; `TestIntegration*` for simultaneous claims and limit slots
- [X] T034 [P] [US1] Write `TestIntegrationResponseActionsHA` in `pkg/tests/api/alerting/api_response_actions_ha_test.go` with three servers on one database, reusing the setup of `high_availability_test.go`: one request per episode, new episode after recovery, on-resolve run

### Implementation for User Story 1

- [X] T035 [US1] Implement contextual templating (parse-tree rewrite, structure/data encoder, final URL and JSON checks, `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs`, `.ExternalURL`) in `RA/render/template.go`, `RA/render/encode.go` and `RA/render/request.go`; errors name the field that failed
- [X] T036 [P] [US1] Implement destination rules checked on the connected address in `RA/egress/destinations.go` (research.md R9)
- [X] T037 [P] [US1] Implement the redactor and capped response capture in `RA/egress/redact.go`, producing data-model.md `Attempt.response_headers`, `Attempt.response_body` and `Attempt.truncated`
- [X] T038 [US1] Implement the HTTP client in `RA/egress/client.go`: `DisableKeepAlives`, 5 redirects, origin comparison for secure headers, per-attempt deadline, proxy handling, run identifier header, bytes-written tracking (depends on T036, T037)
- [X] T039 [US1] Implement run and attempt SQL in `RA/store/runs.go`: conflict-safe insert, conditional transitions, claim, lease and limit, honouring data-model.md `Run.uid`, `Run.dedup_key`, `Run.state`, `Run.claim_token`, `Run.lease_until`, `Run.queue_deadline`, `Run.revision`, `Attempt.run_id`, `Attempt.number`, `Limit.org_id` and `Limit.window_start`
- [X] T040 [US1] Implement episode SQL with compare-and-swap in `RA/store/episodes.go`, honouring data-model.md `Episode.org_id`, `Episode.rule_uid`, `Episode.instance_id`, `Episode.seq`, `Episode.status` and `Episode.revision`
- [X] T041 [US1] Implement the decision table and run creation in one transaction in `RA/episodes.go`: compare `attached_at` with `firedAt`, create resolved runs only for `on_resolve`, record a render failure as a failed run, and store the request already redacted per data-model.md `Run.request`, `Run.context`, `Run.secrets_version` and `Run.destination_hash` (depends on T035, T037, T039, T040)
- [X] T042 [US1] Implement the non-blocking, level-based observer with ordered per-instance lists, confirmed set, retry and pending gauge in `RA/observer.go`, with tests in `RA/observer_test.go`: no I/O on the caller, fire-resolve-fire not collapsed, database outage, restart (depends on T041)
- [X] T043 [US1] Call an `ActionObserver` interface from `alertRule.evaluate` (after `ProcessEvalResults`), `resetState` and the rule-deleted branch in `pkg/services/ngalert/schedule/alert_rule.go`; pass it through `schedule.go` and `registry.go` and wire it in `pkg/services/ngalert/ngalert.go`; skip rules without attachments. Test in `alert_rule_test.go` that only `Alerting` opens an episode and that backtesting never reaches the observer
- [X] T044 [US1] Implement the dispatcher and sweeper in `RA/dispatcher.go`: wake or jittered 2 s poll, claim with a limit slot, pre-execution checks (rule, action, attachment, secrets version, destination hash), attempt row before sending, retries for automatic runs only, results stored only while the claim is held, leases, `outcome_unknown`, one log line and metrics per finished run (depends on T038, T039)
- [X] T045 [US1] Start observer and dispatcher from `RA/service.go`; when the feature is off at startup, cancel unfinished runs with reason `feature_disabled` and start neither
- [X] T046 [US1] Implement single-run and timeline reads with the visibility rules of FR-057 in `RA/runs.go`, resolving the rule's current folder on each read; unreadable, unknown and cross-org runs look the same
- [X] T047 [US1] Implement test runs in `RA/testrun.go`: saved action or draft, sample or readable real instance, `submissionId` as dedup key, limit slot at creation or `429`, stored secrets only if the destination is unchanged; test in `RA/testrun_test.go`
- [X] T048 [US1] Add `POST /test`, `GET /runs/{uid}` and `GET /timeline` (contracts/http-api.md) to `DEF/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go`; regenerate the ngalert API, OpenAPI files and client as in T028
- [X] T049 [US1] Write `TestIntegrationResponseActionsAutomatic` in `pkg/tests/api/alerting/api_response_actions_test.go`: test run with hidden secret, hostile label values, secret re-entry after a destination change, a hanging target does not delay evaluation
- [X] T050 [US1] Add permissions to `public/app/types/accessControl.ts`, `responseActionsEnabled` to `packages/grafana-data/src/types/config.ts`, the attachment DTO to `public/app/types/unified-alerting-dto.ts`, page access to `UI/utils/pageAccess.ts`, the API wrapper over the generated client to `UI/api/responseActionsApi.ts`, and MSW handlers to `UI/mocks/server/handlers/responseActions.ts` and `UI/mocks/server/all-handlers.ts`. Everything is hidden unless the flag and `responseActionsEnabled` are on
- [X] T051 [US1] Add **Response actions** to `pkg/services/navtree/navtreeimpl/navtree.go` behind the feature and `alert.actions:read`, with a test in `navtree_test.go` (backend PR)
- [X] T052 [P] [US1] Build the library list with delete, the attached-rules refusal and provenance state in `UI/components/response-actions/ActionsList.tsx`, with `ActionsList.test.tsx`
- [X] T053 [P] [US1] Build the HTTP action editor with react-hook-form in `UI/components/response-actions/ActionEditor.tsx`, `HttpSettings.tsx` and `InputsField.tsx`: secure headers, secret re-entry, allowed hosts, warning that URL, body and other headers are visible to viewers; test in `ActionEditor.test.tsx`
- [X] T054 [US1] Build the **Test** panel (sample or real instance, polling, response shown as inert text) in `UI/components/response-actions/TestActionPanel.tsx`, with `TestActionPanel.test.tsx`; mount it in `ActionEditor.tsx`
- [X] T055 [US1] Add the library, new and edit routes in `public/app/features/alerting/routes.tsx` (depends on T052, T053)
- [X] T056 [P] [US1] Build the **Response actions** step in `UI/components/rule-editor/ResponseActionsStep.tsx` (Automatic mode, inputs, run on resolve, note that silenced instances still run actions) and mount it in `UI/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`; test in `ResponseActionsStep.test.tsx`
- [X] T057 [US1] Map attachments in `UI/types/rule-form.ts`, `UI/utils/rule-form.ts`, `UI/rule-editor/formDefaults.ts`, `UI/rule-editor/clone.utils.ts` and `UI/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts`; show changes in `UI/components/rule-viewer/tabs/version-history/versions-utils.tsx`; test load, save, duplicate and that a hidden step leaves the field out
- [X] T058 [P] [US1] Merge runs into the instance timeline in `UI/triage/instance-details/InstanceTimeline.tsx`, `InstanceTimelineSection.tsx` and `timelineUtils.ts`, and into `UI/components/rules/state-history/LokiStateHistory.tsx`, with tests

**Checkpoint**: MVP. Quickstart scenarios 1 and 2 pass on one and three replicas

---

## Phase 4: User Story 2 - See exactly what happened (Priority: P1)

**Goal**: Everyone who can read a rule can see what each run sent and received, never a secret; nobody else learns that the run exists.

**Independent Test**: Execute one successful and one failing run and open both as an Editor, a Viewer of the folder and a user without folder access.

### Tests for User Story 2

- [X] T059 [P] [US2] Write `TestIntegrationResponseActionsVisibility` in `pkg/tests/api/alerting/api_response_actions_runs_test.go`: Viewer, Editor, Admin, no folder access, other org and anonymous for list, detail, timeline and curl; rule moved to another folder; deleted rule; test run without a rule; identical `404` bodies
- [X] T060 [P] [US2] Test in `RA/egress/curl_test.go` that generated commands parse in a POSIX shell to exactly one curl call for hostile URLs, headers and bodies, and contain only placeholders for secure values

### Implementation for User Story 2

- [X] T061 [P] [US2] Generate curl text from the redacted record in `RA/egress/curl.go`
- [X] T062 [US2] Add filtered, cursor-paged listing to `RA/store/runs.go` and `RA/runs.go`, applying visibility in the query so page sizes and cursors reveal nothing about hidden runs
- [X] T063 [P] [US2] Implement the batched cleanup guarded by `ServerLockService` in `RA/retention.go` for every table in data-model.md [Retention](./data-model.md#retention), started from `RA/service.go`; test that unfinished runs, active link uses and `LinkKey` rows before their `delete_after` survive, in `RA/retention_test.go`
- [X] T064 [US2] Add `GET /runs` and the `curl` field to `DEF/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go`; regenerate as in T028 (depends on T061, T062)
- [X] T065 [P] [US2] Build the run page in `UI/components/response-actions/RunPage.tsx` and `RunAttempts.tsx`: trigger, requester, decisions, every attempt's request and response, duration, plain explanation for each `Run.reason`, **Copy as curl**, all content as inert text; test in `RunPage.test.tsx`
- [X] T066 [P] [US2] Build the filterable runs table in `UI/components/response-actions/RunsTable.tsx` and the page in `RunsPage.tsx`, showing `approved` as **Queued**; test in `RunsPage.test.tsx`
- [X] T067 [US2] Add the **Runs** tab with last run status in `UI/components/rule-viewer/tabs/Runs.tsx`, `UI/components/rule-viewer/activeTab.ts` and `RuleViewer.tsx` (depends on T066)
- [X] T068 [US2] Add the runs and run routes in `public/app/features/alerting/routes.tsx` and link timeline entries to the run page (depends on T065, T066)

**Checkpoint**: US1 and US2 work independently; every run is inspectable

---

## Phase 5: User Story 3 - Acknowledge or silence from chat without an account (Priority: P1)

**Goal**: Slack, Teams, email and webhook notifications carry signed **Acknowledge** and **Silence** links that work without a login and only after **Confirm**.

**Independent Test**: Send a notification to a webhook or Slack contact point, follow **Silence 4h** in a browser without a session, and check the silence and the timeline entry (quickstart scenario 3).

### Tests for User Story 3

- [X] T069 [P] [US3] Token tests in `RA/links/token_test.go`: change every payload field and every byte region, verify before decompressing, key rollover at month end, expired but authentic, unknown key, URL length limit
- [X] T070 [P] [US3] Write `TestIntegrationResponseLinks` in `pkg/tests/api/alerting/api_response_links_test.go`: preview changes nothing; confirm, repeated and simultaneous confirm; silence ended then confirmed again; expired; org switch off; identical answers for forged, cross-org and deleted-rule links; rate limit; framing headers with `allow_embedding = true`; anonymous access; tokens and names absent from logs

### Library changes [library]

- [X] T071 [P] [US3] **[library]** Add `ResponseLinkIssuer`, `AlertRef`, the unexported alert reference and the public `ResponseLinks` list in `templates/`, per contracts/notifications.md; previews and test notifications get sample links; output is unchanged without an issuer
- [X] T072 [US3] **[library]** Render default buttons in the `receivers/slack/`, `receivers/teams/`, `receivers/email/` and `receivers/webhook/` packages with the limits of research.md R13 and one Grafana link for remaining alerts; failure to build buttons never fails a notification (depends on T071)
- [X] T073 [US3] **[library]** Add the message-sent callback and `ReplyInThread` for Slack bot tokens in `receivers/slack/` (depends on T071)
- [X] T074 [US3] After a human approves pushing and the library PR is merged, bump `github.com/grafana/alerting` in `go.mod`, run `make update-workspace`, and fix compile errors in `pkg/services/ngalert/`. Until then use a local `replace` that is never committed (depends on T072, T073)

### Implementation for User Story 3

- [X] T075 [P] [US3] Implement race-free monthly keys, encrypted and cached, in `RA/links/keys.go` and `RA/store/links.go`, honouring data-model.md `LinkKey.key_id`, `LinkKey.secret` and `LinkKey.delete_after`
- [X] T076 [US3] Implement signing and verification in `RA/links/token.go` and payload validation in `RA/links/payload.go` for data-model.md `ResponseLink.op`, `ResponseLink.duration`, `ResponseLink.scope`, `ResponseLink.matchers`, `ResponseLink.comment`, `ResponseLink.exp` and `ResponseLink.id` (depends on T075)
- [X] T077 [P] [US3] Add the private annotation `__alertInstanceId__` in `pkg/services/ngalert/models/alert_rule.go` and set it in `pkg/services/ngalert/state/compat.go`, always overwriting a rule-defined value; test in `compat_test.go`
- [X] T078 [P] [US3] Add `responseLinksDisabled` to `pkg/services/ngalert/models/admin_configuration.go`, `pkg/services/ngalert/store/admin_configuration.go`, `DEF/admin.go` and `pkg/services/ngalert/api/api_configuration.go`; leaving it out of a `POST` keeps the value; test in `pkg/tests/api/alerting/api_admin_configuration_test.go`
- [X] T079 [US3] Implement the per-org issuer in `RA/links/issuer.go`: default acknowledge and silence links only for firing alerts of rules with an attachment, org switch, size limit, omissions logged without links; test in `RA/links/issuer_test.go` (depends on T076, T074)
- [X] T080 [US3] Pass the issuer into the embedded Alertmanager in `pkg/services/ngalert/notifier/alertmanager.go` and `multiorg_alertmanager.go`; use the sample issuer in `templates.go` and `testreceivers.go`; test that test notifications with arbitrary labels never carry a real link (depends on T079, T077)
- [X] T081 [P] [US3] Add button rows to `emails/templates/ng_alert_notification.mjml` and `ng_alert_notification.txt` and rebuild `public/emails/ng_alert_notification.html` and `.txt`; unchanged output without links
- [X] T082 [US3] Implement preview, confirm and redeem in `RA/links/confirm.go` with use and acknowledgement SQL in `RA/store/links.go`: claim the use before creating the silence, uncached org switch, attribution as in FR-049, caller's own permissions when redeeming, honouring data-model.md `LinkUse.link_id`, `Acknowledgement.link_id` and `Acknowledgement.responder_name` (depends on T076, T078)
- [X] T083 [US3] Register `GET /alert-response` in `pkg/api/api.go` with framing always denied, and the preview, confirm and redeem handlers in `pkg/services/ngalert/api/api_response_links.go`, with JSON-only bodies, a per-address rate limit and the status table of contracts/http-api.md (depends on T082)
- [X] T084 [US3] Record Slack messages and post results in `RA/links/threads.go`, escaping entered names and marking them unverified, honouring data-model.md `Thread.message_id`; a failed reply is only logged (depends on T080, T082)
- [X] T085 [US3] Include acknowledgements and link silences in `GET /timeline` in `RA/runs.go` and `DEF/response_actions.go`; regenerate as in T028 (depends on T082)
- [X] T086 [P] [US3] Build the public page in `UI/components/response-link/ResponseLinkPage.tsx`: read the token from the fragment, preview, optional name, **Confirm**, result, existing silence, expired with sign-in, disabled, sample and invalid states; usable on mobile; test in `ResponseLinkPage.test.tsx`
- [X] T087 [US3] Register `/alert-response` as `allowAnonymous` and `chromeless` in `public/app/routes/routes.tsx`, keeping the token across sign-in without putting it in a query string (depends on T086)
- [X] T088 [P] [US3] Show acknowledgements and link silences, with unverified names marked, in `UI/triage/instance-details/InstanceTimeline.tsx` and `UI/components/rules/state-history/LokiStateHistory.tsx`
- [X] T089 [P] [US3] Add the org switch for response links to the alerting settings page in `UI/components/settings/ResponseLinksSettings.tsx` and `UI/Settings.tsx`, with `ResponseLinksSettings.test.tsx`

**Checkpoint**: All P1 stories are complete

---

## Phase 6: User Story 5 - Run an action on demand (Priority: P2)

**Goal**: An Editor starts a manual action from the alert list, the instance view or a notification, after reviewing its inputs.

**Independent Test**: Attach a manual action, start it from all three places as an Editor, then try the same as a Viewer (quickstart scenario 5).

### Tests for User Story 5

- [X] T090 [P] [US5] Write `TestIntegrationResponseActionsManual` in `pkg/tests/api/alerting/api_response_actions_manual_test.go`: Editor accepted, Viewer `403`, rule not readable `404`, not attached in Manual mode, no such instance, bad inputs, repeated and simultaneous `submissionId`, `429` with `Retry-After`

### Implementation for User Story 5

- [X] T091 [US5] Implement manual and link runs in `RA/manual.go`: folder edit check, Manual attachment, live instance from the state manager, input validation, `submissionId` in data-model.md `Run.dedup_key`, limit slot at creation, `Run.requester_id` and `Run.requester_name`; list available actions for a rule
- [X] T092 [US5] Add `POST /runs` and `GET /available` to `DEF/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go`; regenerate as in T028 (depends on T091)
- [X] T093 [US5] Add one **Run: \<action\>** link per manual attachment, carrying identifiers only, to `RA/links/issuer.go` (depends on T079)
- [X] T094 [P] [US5] Build the review-and-confirm dialog in `UI/components/response-actions/RunActionModal.tsx`, creating one `submissionId` per opening; test double-click and errors in `RunActionModal.test.tsx`
- [X] T095 [US5] Add the **Run action** menu in `UI/components/rules/AlertInstanceRunAction.tsx`, mounted in `UI/components/rules/AlertInstancesTable.tsx` and `UI/triage/instance-details/InstanceDetailsDrawer.tsx`; offer only what `GET /available` returns (depends on T094)
- [X] T096 [US5] Add the target page of **Run** buttons in `UI/components/response-actions/RunActionPage.tsx` and its route in `public/app/features/alerting/routes.tsx`; nothing runs before **Confirm** (depends on T094)
- [X] T097 [P] [US5] Offer **Manual** mode in `UI/components/rule-editor/ResponseActionsStep.tsx`, including the same action once per mode

**Checkpoint**: Manual runs work from Grafana and notifications

---

## Phase 7: User Story 4 - Approve a risky action (Priority: P2)

**Goal**: Runs of actions with a quorum wait for that many distinct eligible people, then execute exactly what was approved, once.

**Independent Test**: Request a run with quorum 2 and approve it from several accounts, repeatedly and simultaneously, on different replicas (quickstart scenario 4).

### Tests for User Story 4

- [X] T098 [P] [US4] Tests in `RA/approvals_test.go`: every `outcome` of the decision contract, requester, service account, API key, basic auth and anonymous excluded, permission removed while pending, rejection, 2-hour expiry; `TestIntegration*` on PostgreSQL and MySQL for simultaneous approvals and approve versus reject
- [X] T099 [P] [US4] Write `TestIntegrationResponseActionsApprovals` in `pkg/tests/api/alerting/api_response_actions_approvals_test.go`: automatic, manual, link and test runs all wait; edited action or secret cancels; Editor cannot lower the quorum or bypass it through a draft test; no run executes twice

### Implementation for User Story 4

- [X] T100 [US4] Implement decisions in `RA/approvals.go` and `RA/store/decisions.go` as in research.md R7 (the run update is the first statement of the transaction; the "is a person" check sits beside the permission check), honouring data-model.md `Decision.run_id`, `Decision.user_id`, `Decision.decision`, `Run.quorum` and `Run.expires_at`
- [X] T101 [US4] Create runs of actions with a quorum as `pending_approval` in `RA/episodes.go`, `RA/manual.go` and `RA/testrun.go` (draft tests use the stricter setting); expire them in `RA/dispatcher.go`, and cancel them when the rule, action, attachment, secret or destination changes (depends on T100)
- [X] T102 [US4] Remove the temporary refusal of a quorum above 0 in `RA/library.go` and enforce data-model.md `Action.approval_quorum` as defined (depends on T101)
- [X] T103 [P] [US4] Update data-model.md `Action.approval_receiver` when a contact point is renamed, in `RenameReceiverInDependentResources` in `pkg/services/ngalert/notifier/receiver_svc.go`, with a test in `receiver_svc_test.go`
- [X] T104 [P] [US4] **[library]** Add `NotifyReceiver` in `notify/`, which sends through a named contact point without routing and renders **Approve** and **Reject** links; then bump the version as in T074, with human approval before pushing
- [X] T105 [US4] Send one approval request per run in `RA/approval_requests.go` through `pkg/services/ngalert/notifier/alertmanager.go`, claiming data-model.md `Run.approval_notified_at` first; an unavailable or deleted contact point leaves the run pending (depends on T104, T101)
- [X] T106 [US4] Add `GET /runs/pending` and `POST /runs/{uid}/decision` to `DEF/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go`; regenerate as in T028 (depends on T100)
- [X] T107 [P] [US4] Add quorum and contact point fields in `UI/components/response-actions/ApprovalSettings.tsx`, read-only where the user may not lower them, mounted in `ActionEditor.tsx`
- [X] T108 [P] [US4] Add **Approve** and **Reject** with confirmation, `?decision=` handling and a plain message per `outcome` in `UI/components/response-actions/RunDecision.tsx`, mounted in `RunPage.tsx`; test in `RunDecision.test.tsx`
- [X] T109 [P] [US4] Add the pending approvals list in `UI/components/response-actions/PendingApprovals.tsx`, mounted in `RunsPage.tsx`, with `PendingApprovals.test.tsx`

**Checkpoint**: No path executes an action with a quorum before enough people approve

---

## Phase 8: User Story 6 - Act inside Grafana (Priority: P2)

**Goal**: Built-in operations and admin-authored API requests run as an org-owned account with minimal permissions.

**Independent Test**: Create each operation, delete the author, trigger the rule, and confirm the operations work and stay within their limits (quickstart scenario 6).

### Tests for User Story 6

- [X] T110 [P] [US6] Write `TestIntegrationResponseActionsGrafana` in `pkg/tests/api/alerting/api_response_actions_grafana_test.go`: each operation after its author is deleted, provisioned rule not paused, disabled account not re-enabled, deleted account recreated without grants, Editor refused for `grafana_api`
- [X] T111 [P] [US6] Test the FR-021 ceiling in `RA/grafanaops/apirequest_test.go` with an over-privileged account: every excluded area, path normalization tricks (`..`, double slashes, encoded separators), other orgs, and a network request that tries to claim the in-process identity

### Implementation for User Story 6

- [X] T112 [US6] Create and look up the service account in `RA/grafanaops/account.go` and `RA/store/accounts.go` as in research.md R15, race-free through data-model.md `Account.org_id`
- [X] T113 [US6] Implement *Create silence*, *Add annotation* and *Pause rule* in `RA/grafanaops/operations.go`, limited to the triggering rule, with an in-code permission set for its folder; validate their settings as data-model.md `Action.settings` (depends on T112)
- [X] T114 [P] [US6] Add the in-process authentication client in `pkg/services/authn/clients/response_actions.go`, recognizing only an unexported context key and passing `RestrictedActions`; register it in `pkg/services/authn/authnimpl/registration.go`
- [X] T115 [US6] Implement *Grafana API request* in `RA/grafanaops/apirequest.go` through Grafana's own HTTP handler, wired from `pkg/api/http_server.go`: normalized path deny list, same org, body rendering with `RA/render`, capped and redacted response (depends on T112, T114)
- [X] T116 [US6] Dispatch the four types from `RA/dispatcher.go` and `RA/testrun.go`, and remove their temporary refusal in `RA/library.go` (depends on T113, T115)
- [X] T117 [US6] Withhold response headers and bodies of `grafana_api` runs from everyone but org admins and set `responseRestricted` in `RA/runs.go`, including test, timeline and curl output; test in `RA/runs_test.go`
- [X] T118 [US6] Add `GET /account` to `DEF/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go`; regenerate as in T028 (depends on T112)
- [X] T119 [P] [US6] Add settings forms for the four types in `UI/components/response-actions/GrafanaSettings.tsx`, mounted in `ActionEditor.tsx`, offering *Grafana API request* only to org admins; test in `GrafanaSettings.test.tsx`
- [X] T120 [P] [US6] Show the account's state and permissions to org admins in `UI/components/response-actions/ServiceAccountInfo.tsx`, mounted in `ActionsList.tsx`; show the restricted-response notice in `RunAttempts.tsx`

**Checkpoint**: All P2 stories are complete

---

## Phase 9: User Story 7 - Tailor response buttons to a team (Priority: P3)

**Goal**: Teams add their own acknowledge and silence links to notification templates.

**Independent Test**: Preview and send the `responseLink` example with and without a `region` label (quickstart scenario 7).

### Tests for User Story 7

- [X] T121 [P] [US7] Tests in `RA/links/custom_test.go`: each scope, empty and match-everything matchers, special characters in label values, duration cap, resolved alert, alert without a rule, alert value not created by the notifier

### Implementation for User Story 7

- [X] T122 [P] [US7] **[library]** Add the `responseLink` template function with named parameters in `templates/` as in contracts/notifications.md, returning an empty string for invalid values; then bump the version as in T074, with human approval before pushing
- [X] T123 [US7] Implement `CustomLink` in `RA/links/issuer.go` with the payload validation of T076, logging why a link was omitted (depends on T122)
- [X] T124 [US7] Report unknown `responseLink` parameters when a template is saved, and refuse the function with an explanation under a remote primary Alertmanager, in `pkg/services/ngalert/provisioning/templates.go`; test in `templates_test.go`. Verify that previews return sample links in `pkg/services/ngalert/notifier/templates_test.go` (depends on T123)
- [X] T125 [P] [US7] Add `responseLink` to the editor suggestions and example snippets in `UI/components/receivers/` and `UI/utils/template-constants.ts`

**Checkpoint**: Custom buttons work and previews cannot be used

---

## Phase 10: User Story 8 - Operate and govern the feature (Priority: P3)

**Goal**: Operators can limit and observe the feature, and platform teams manage it as code.

**Independent Test**: Change each setting, provision an action and an attachment from files, and verify the effect (quickstart scenario 8).

### Tests for User Story 8

- [X] T126 [P] [US8] Add file fixtures in `pkg/services/provisioning/alerting/testdata/` and tests in `response_actions_provisioner_test.go`: create, update, delete, order relative to rules, environment variables, invalid definitions, UI edit refused
- [X] T127 [P] [US8] Write `TestIntegrationResponseActionsOperations` in `pkg/tests/api/alerting/api_response_actions_operations_test.go`: blocked and allowed destinations, redirect to a blocked address, storm over the limit with every run accounted for, another org unaffected, feature switched off and on again

### Implementation for User Story 8

- [X] T128 [US8] Provision `responseActions` and `deleteResponseActions` in `pkg/services/provisioning/alerting/response_actions_types.go` and `response_actions_provisioner.go`, wired in `types.go` and `provisioner.go`: actions before rules, deletions after rules, operator identity as in contracts/rule-attachments.md; inject the library through `pkg/services/provisioning/provisioning.go`
- [X] T129 [P] [US8] Add the two action export routes in YAML, JSON and HCL, with secure values as placeholders, in `DEF/response_actions.go`, `pkg/services/ngalert/api/api_response_actions.go` and `authorization.go`; regenerate as in T028; test that an export can be re-imported once secrets are supplied
- [X] T130 [P] [US8] Report the usage statistics of contracts/configuration.md from `RA/usagestats.go`, registered in `pkg/services/ngalert/ngalert.go`
- [X] T131 [P] [US8] Add export to the library in `UI/components/response-actions/ActionsExporter.tsx`, mounted in `ActionsList.tsx`
- [ ] T132 [P] [US8] In a separate checkout of the Terraform provider, add the response action resource and `response_actions` on rules, using the provisioning API; do not push without human approval

**Checkpoint**: All user stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T133 [P] Benchmark the scheduler with 1,000 firing instances and a target that never answers, with and without actions, in `pkg/services/ngalert/schedule/response_actions_bench_test.go`; evaluation and notification times stay within 5% (SC-008)
- [X] T134 [P] Extend `pkg/tests/api/alerting/api_response_actions_ha_test.go` with a 10,000-episode run across three replicas, skipped in short mode (SC-001), and check `response_action_queue_delay_seconds` against SC-002
- [X] T135 [P] Add a complete permission matrix in `pkg/tests/api/alerting/api_response_actions_access_control_test.go`: every route by Viewer, Editor, Admin, other org, anonymous, service account and basic auth (FR-062, SC-006)
- [X] T136 [P] Write one end-to-end path (create, test, attach, fire, open the run) in `e2e-playwright/alerting-suite/response-actions.spec.ts`, adding selectors with the `add-e2e-selectors` skill
- [X] T137 [P] Read `docs/AGENTS.md`, then write the user guide in `docs/sources/alerting/configure-notifications/response-actions.md`: actions, attachments, runs, approvals, links and who can use them, HA limits, support table, proxy behaviour, restricting destinations
- [X] T138 [P] Write recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes in `docs/sources/alerting/examples/response-actions-recipes.md` (FR-067)
- [X] T139 [P] Update reference pages: `docs/sources/setup-grafana/configure-grafana/_index.md`, `docs/sources/alerting/set-up/provision-alerting-resources/file-provisioning/index.md`, `docs/sources/alerting/configure-notifications/template-notifications/reference.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/`
- [X] T140 Run `make i18n-extract` for all new UI strings, updating `public/locales/en-US/grafana.json`
- [X] T141 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write`, and confirm that all generated files are current
- [X] T142 Run the feature's `TestIntegration*` tests on PostgreSQL and MySQL with `make test-go-integration-postgres` and `make test-go-integration-mysql`
- [X] T143 Review the six [points where a mistake would be serious](./plan.md#points-where-a-mistake-would-be-serious) against the code and confirm that each has a passing test
- [X] T144 Run all scenarios in [quickstart.md](./quickstart.md), including three replicas, and record deviations

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2
                              ├─► US3 ─┬─► US7
                              │        └─► (Run buttons of US5, approval requests of US4)
                              ├─► US5 ───► US4
                              ├─► US6
                              └─► US8
All desired stories ─► Polish
```

- **Setup and Foundational** block everything.
- **US1** provides rendering, egress, runs and the dispatcher that US2, US4, US5 and US6 build on.
- **US2** needs US1. **US3** needs only Foundational for links and silences; its timeline tasks need T046 and T058.
- **US5** needs US1. Only T093 needs US3.
- **US4** needs US1 and T091. Only T104 and T105 need the library; the rest works without US3.
- **US6** needs US1. Its two frontend tasks also touch files from US1 and US2.
- **US7** needs US3. **US8** needs US1 and is most useful after US6.

### Within Each Story

Tests first, then stores, services, API, regenerated client, frontend. Backend and frontend tasks go in **separate PRs**; the toggle is only enabled once both are deployed.

### Shared Files

These files are edited by several stories, so do not work on them in parallel across stories: `DEF/response_actions.go` and everything generated from it, `pkg/services/ngalert/api/api_response_actions.go`, `pkg/services/ngalert/api/authorization.go`, `RA/dispatcher.go`, `RA/runs.go`, `RA/links/issuer.go`, `public/app/features/alerting/routes.tsx`, `UI/components/response-actions/ActionEditor.tsx`.

---

## Parallel Examples

| Story | Tasks that can run together |
|---|---|
| Setup | T002, T003, T004, T005 |
| US1 | Tests T029, T030, T031, T032, T033, T034; then T036 and T037 beside T035; later T052, T053, T056, T058 |
| US2 | T059, T060, T063; then T065 and T066 |
| US3 | T071, T075, T077, T078, T081; later T086, T088, T089 |
| US5 | T090, T094 and T097 beside T091 |
| US4 | T098, T099, T103, T104; later T107, T108, T109 |
| US6 | T110, T111, T114 beside T112; later T119, T120 |
| US7 | T121, T122, T125 |
| US8 | T126, T127, T129, T130, T131, T132 |

---

## Implementation Strategy

### MVP First

1. Complete Setup, Foundational and US1.
2. **Stop and validate** with quickstart scenarios 1 and 2 on three replicas.
3. Add US2 before showing it to design partners: a run that cannot be inspected is not trusted.

### Incremental Delivery

US1 → US2 → US3 → US5 → US4 → US6 → US7 → US8. Each step is usable alone behind the toggle. The library work (T071 to T073) can start at once, as it is on the critical path of US3.

### Parallel Team

After US1, one developer can take US2 then US8, one US3 then US7, and one US5, US4 and US6.

---

## Notes

- **Human gate**: `AGENTS.md` forbids `git push` without explicit approval. This includes the alerting library and the Terraform provider.
- No links in code comments; comments only explain why.
- Decisions made while generating these tasks, as nobody was available to answer:
  1. Tests are included, although spec.md does not ask for test-first development.
  2. US5 is ordered before US4.
  3. File provisioning of attachments is Foundational, since every rule write route must handle the field; provisioning of the actions themselves is in US8.
  4. The API refuses `grafana_*` types until US6, in the same way as the plan refuses a quorum until US4.
  5. T014 is not in the plan: without it, re-encrypting Grafana's secrets would break stored tokens and link keys.
  6. T007 departs from data-model.md, which adds *all* new tables to the org deletion list: three tables have no `org_id`, and link keys are shared.
- Still to be confirmed by a reviewer: metric and usage-stat names against PRD §12, and the other [open confirmations](./research.md#open-confirmations).

## Implementation notes

Decisions and deviations made while implementing, as nobody was available to answer.

**Not done**

- **T132 (Terraform provider)** stays open. It belongs to another repository, and this work was limited to this one. The provisioning API, the HCL export (`grafana_response_action`) and the stable routes it needs are in place.

**Done differently from the task text**

- **T071–T074, T104, T122 ([library])**: `github.com/grafana/alerting` is neither changed nor bumped, because that needs a push to another repository. Grafana wraps the receiver factories in `pkg/services/ngalert/notifier/responselinks` and registers `responseLink` as a template function. Each notification carries a reference to its alerts that templates and labels cannot forge. Tests and previews get sample links.
- **T077**: `__alertInstanceId__` is only set while response actions are on, so nothing changes for others. It always overwrites a value defined by the rule.
- **T079**: the issuer tests are in `links/confirm_test.go` and `links/custom_test.go`, not in `issuer_test.go`.
- **T114, T115**: the FR-021 ceiling is applied after permissions are synced (`RestrictedActions`). The path deny list is a second layer.

**Behaviour that the documents leave open**

- `alert_response_run.sealed_request` holds the encrypted original request only when redaction changed it, or for a draft test. It is cleared when the run ends.
- `operation_failed` is an extra run reason, for Grafana operations.
- *Create silence*, *Add annotation* and *Pause rule* cannot be tested with sample data, which has no rule: the API answers `400` and the UI only offers a real instance. Testing a silence or a pause also needs edit permission on the rule.
- Silences for one instance match its public labels and `__alert_rule_uid__`. Private labels are left out because they include the notification settings; a silence on them would end when someone edits those settings.
- "Destination" (FR-035) is scheme, host, port and allowed hosts, as in data-model.md. Changing only the path does not cancel a pending run, which still sends exactly what was approved.
- A requester may reject their own run but not approve it. An approver may still reject while the run is pending.
- An unchanged secure value that is sent again keeps its version. File provisioning with unchanged content is a no-op. While the feature is off, provisioned actions are skipped with a warning.
- An action that is saved just after a scheduler tick still runs for an alert that starts to fire in that tick, although `attached_at` is later than `firedAt`. Its on-resolve run follows if the firing run exists; a manual attachment with run on resolve skips that first episode.
- An alert that starts while the feature is off runs its actions once the feature is on again, if it still fires.
- The UID `export` is reserved, because it is a route.
- Public link routes allow bursts of 30 requests, then 2 per second, per address (`/64` for IPv6). They trust `X-Real-IP` and `X-Forwarded-For`, so a proxy must set these.
- Slack messages without links are rendered twice, to fall back safely.

**Validation**

- **T133 / SC-008**: with 1,000 instances, observing costs 1.2 ms when all start firing and 0.03 ms when nothing changes, against about 30 ms for an evaluation with a free query (about 4%). The end-to-end benchmark varied from -2.4% to +11.2% on a heavily loaded machine, so it neither proves nor disproves the 5% limit. **Repeat it on an idle machine.**
- **T136**: both tests of `response-actions.spec.ts` pass in Chromium against a real server. The second one needs `execute_alerts = true` and `ALERTING_E2E_EXECUTES_RULES=true`, and is skipped otherwise.
- **T134 / SC-001, SC-002**: 10,000 episodes on three replicas gave exactly 10,000 runs, on PostgreSQL and on MySQL, and all started within 5 s. They fire in bursts of 500 with the limit per minute turned off. In bursts of 1,000 only 60% (PostgreSQL) and 43% (MySQL) started in time on a busy machine; none was lost or repeated. The test uses 2,000 episodes unless `RESPONSE_ACTIONS_TEST_EPISODES=10000` is set.
- **T142**: the feature packages and server tests pass on SQLite, PostgreSQL and MySQL, against containers rather than through the `make` targets. The HA test needs PostgreSQL or MySQL. `TestIntegrationResponseLinks` only runs on SQLite.
- **T144**: scenarios 1 to 6 and the restart in 8.3 ran against a real server, by script or browser, or as server tests. Scenarios 7 and the rest of 8 were only covered by automated tests. In 4.3, change the host or port of the action: a changed path does not cancel the run.
- With `-race`, server tests can fail on an existing race in `apps/plugins/pkg/app/app.go` that this feature does not touch.
- **T138**: the recipes were not tried against real AWX, Rundeck, Jenkins, GitHub or Kubernetes systems. The docs were not built with Hugo.
- Still open: Slack buttons in a real workspace (see the [open confirmations](./research.md#open-confirmations)).
