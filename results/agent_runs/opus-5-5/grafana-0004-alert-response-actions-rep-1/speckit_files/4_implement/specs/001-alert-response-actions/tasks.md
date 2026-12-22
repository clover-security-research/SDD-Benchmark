---

description: "Task list for Alert Response Actions (alertingResponseActions)"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives an "Independent Test" for every story, plan.md (gate G2) and quickstart.md define per-layer test suites, and the repository's AGENTS.md requires tests for new functionality. Go tests use `testing/synctest` for time (backoff, expiry, sweeper), never sleeps; SQL-matrix tests are named `TestIntegration*`; frontend tests follow the `frontend-testing-strategy` skill and the alerting `TESTING.md` (MSW, RBAC enabled).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

**Decisions made while generating tasks** (nobody was available to answer questions):

- Tests are generated (see above) and written before the implementation in each story.
- The upstream `github.com/grafana/alerting` change (research R11) is scheduled in Setup so it can start first, but only US4 and US6 depend on it.
- Run-history retention is placed in US2 (acceptance scenario 2.5); the per-org rate cap, the org admin switch's API/UI and feature-off behaviour are placed in US7; the `response_links_enabled` read path is in US4 because links must already honour it.
- Manual runs (preview/create) are placed in US3 because its acceptance scenarios 3.1 and 3.2 define them; US4's **Run** buttons only redirect into that flow.
- Metrics are registered once in Foundational; each story increments them where its code runs.
- Field constraints are cited as `data-model.md <Entity>.<field>` using the entity headings in data-model.md (Action, ActionInput, HTTPSettings, GrafanaSettings, Attachment, Run, RenderedRequest, Approval, Acknowledgement, Rate window, Alerting actions identity, Response link, Org setting). Constraints are not restated unless a task narrows them.
- Backend and frontend tasks must land in separate PRs (AGENTS.md, research R20). No task pushes; pushing requires human approval.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Paths are relative to the repository root unless prefixed with the upstream module `github.com/grafana/alerting`

## Path Conventions

- Backend engine: `pkg/services/ngalert/responseactions/`
- Backend store: `pkg/services/ngalert/store/responseactions/`
- Frontend feature folder: `public/app/features/alerting/unified/response-actions/`
- Abbreviations used below: `RA` = `pkg/services/ngalert/responseactions`, `RAS` = `pkg/services/ngalert/store/responseactions`, `FE` = `public/app/features/alerting/unified`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration and the upstream module change that must start first

- [X] T001 Add the `alertingResponseActions` feature toggle in `pkg/services/featuremgmt/registry.go` exactly as specified in contracts/configuration-rbac-observability.md §1, then run `make gen-feature-toggles` to regenerate the Go, frontend and docs toggle files
- [X] T002 [P] Add `UnifiedAlertingResponseActionsSettings` and parse the `[unified_alerting.response_actions]` section (all keys and defaults from contracts/configuration-rbac-observability.md §2, research R17) in `pkg/setting/setting_unified_alerting.go`, failing startup on invalid durations, negative caps or malformed CIDR/glob entries; expose an `IsResponseActionsEnabled(features)` helper that requires both the toggle and `enabled = true`
- [X] T003 [P] Add table tests for parsing, defaults and invalid values of `[unified_alerting.response_actions]` in `pkg/setting/setting_unified_alerting_test.go`
- [X] T004 [P] Document the `[unified_alerting.response_actions]` section with the comments from contracts/configuration-rbac-observability.md §2 in `conf/defaults.ini` and `conf/sample.ini`
- [ ] T005 [P] Upstream PR in `github.com/grafana/alerting`: add the optional `ResponseLinkProvider` interface (`Links`, `Sign`, `Preview`) to `notify.GrafanaAlertmanagerOpts`, `ResponseLinks map[string]{Label, URL}` on `templates.ExtendedAlert`, the `responseLink` template function returning `[invalid response link: <reason>]` on failure, Slack (bot token and incoming webhook) `actions` URL buttons, Teams `Action.OpenUrl`, email button row in `ng_alert_notification`, and the optional webhook `responseLinks` object, with unchanged output when no provider/links are present (research R11, contracts/response-links.md §3–§4); include receiver golden tests in that repository — **BLOCKED (external)**: requires a PR to the separate `github.com/grafana/alerting` repository, which cannot be made from this working tree. The Grafana-side provider it would call is implemented in `pkg/services/ngalert/responseactions/links/provider.go` (`Links`, `Sign`, `TemplateLink`, `Preview`).
- [ ] T006 Point `go.mod` at the T005 branch with a temporary `replace github.com/grafana/alerting => ...` (to be replaced by a released version before merge) and run `make update-workspace` if needed, in `go.mod` / `go.sum` — **BLOCKED (external)**: depends on the T005 branch existing; `go.mod` is unchanged.
- [X] T007 [P] Add a `responseActionsEnabled()` helper (toggle on) in `public/app/features/alerting/unified/featureToggles.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, domain models, RBAC, stores, service wiring and API scaffolding that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T008 Create `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with the tables `alert_action` (data-model.md §1 Action, incl. `UQE_alert_action_org_id_uid` and `UQE_alert_action_org_id_name`), `alert_action_run` (§3 Run, incl. the exactly-once guard `UQE_alert_action_run_episode` on Run.org_id, Run.rule_uid, Run.action_uid, Run.instance_fingerprint, Run.transition, Run.episode_at, and the other listed indexes), `alert_action_approval` (§4 Approval, incl. `UQE_alert_action_approval_run_user` on Approval.run_uid + Approval.user_uid), `alert_acknowledgement` (§5 Acknowledgement), `alert_action_rate_window` (§6 Rate window, PK Rate window.org_id + Rate window.window_start), `alert_action_identity` (§7, unique Alerting actions identity.org_id), the nullable Text columns `alert_rule.response_actions` and `alert_rule_version.response_actions` (§2 Attachment) and the nullable Bool `ngalert_configuration.response_links_enabled` (§9 Org setting.response_links_enabled); register it at the end of `pkg/services/sqlstore/migrations/migrations.go`
- [X] T009 [P] Create the domain types and shape validation in `pkg/services/ngalert/models/response_actions.go`: `Action` (validate data-model.md Action.name, Action.type, Action.approval_quorum, Action.requires_approval, and that type-specific settings match Action.type), `ActionInput` (ActionInput.name, ActionInput.type, ActionInput.default, ActionInput.required), `HTTPSettings` (HTTPSettings.method, HTTPSettings.url template parse, HTTPSettings.headers, HTTPSettings.body, HTTPSettings.acceptedStatusCodes, HTTPSettings.timeoutSeconds, HTTPSettings.allowedHostPattern), `GrafanaSettings` (GrafanaSettings.operation, GrafanaSettings.silence, GrafanaSettings.annotation, GrafanaSettings.apiRequest path prefix), `ResponseActionAttachment` (Attachment.mode, Attachment.runOnResolve, Attachment.inputs template parse), `Run` with typed enums for Run.trigger, Run.transition, Run.state, Run.state_reason, `RenderedRequest`, `Approval` (Approval.decision, Approval.source), `Acknowledgement` (Acknowledgement.actor_kind, Acknowledgement.source), and an attachment hash helper `sha256(canonicalJSON)` for Run.attachment_hash; templates are parsed with the `github.com/grafana/alerting` template engine
- [X] T010 [P] Add table tests for every validation rule of T009 in `pkg/services/ngalert/models/response_actions_test.go`
- [X] T011 Add `ResponseActions []ResponseActionAttachment` to `models.AlertRule` in `pkg/services/ngalert/models/alert_rule.go`, include it in the rule copy/equality/diff helpers so versions record changes, and validate shape in `ValidateAlertRule` (Attachment.actionUid unique within the rule, at most 10 attachments, refused on recording rules, Attachment.runOnResolve only with `mode=automatic`, per data-model.md §2 Constraints); add cases to `pkg/services/ngalert/models/alert_rule_test.go`
- [X] T012 Map `response_actions` JSON on both `alert_rule` and `alert_rule_version` in `pkg/services/ngalert/store/rules/models.go` and `pkg/services/ngalert/store/rules/compat.go`, and add a store query `ListRulesAttachingAction(orgID, actionUID)` in `pkg/services/ngalert/store/rules/alert_rule.go` (used by action delete and the link cache)
- [X] T013 [P] Add `alert.actions:read`, `alert.actions:write`, `alert.actions:approve` to `pkg/services/accesscontrol/models.go` and the fixed roles `fixed:alerting.actions:{reader,writer,approver}` with default grants, plus inclusion in `fixed:alerting:reader`/`fixed:alerting:writer`, in `pkg/services/ngalert/accesscontrol/roles.go` (contracts/configuration-rbac-observability.md §3)
- [X] T014 [P] Create authorization helpers in `pkg/services/ngalert/accesscontrol/response_actions.go` — `AuthorizeReadRuns` (`alert.rules:read` on folder, plus a readable-folder filter reusing the ruler API's folder helper), `AuthorizeActOnInstance` (`alert.instances:create` on the folder, same evaluator as `createRuleSilenceEvaluator`), `AuthorizeApprove` (evaluated at call time) — with tests in `pkg/services/ngalert/accesscontrol/response_actions_test.go`
- [X] T015 [P] Create `pkg/services/ngalert/metrics/response_actions.go` with the four metrics and bounded labels of contracts/configuration-rbac-observability.md §4 and register them once through `NGAlert` in `pkg/services/ngalert/metrics/ngalert.go`
- [X] T016 Implement the action store in `pkg/services/ngalert/store/responseactions/action_store.go`: Get/List (type, query, paging)/Create/Update/Delete with optimistic concurrency on data-model.md Action.version, uniqueness of Action.uid and Action.name (case-insensitive check), and Action.secure_settings stored encrypted via `secrets.Service` and only read through a separate `GetSecureSettings` used by the executor
- [X] T017 Implement the run store in `pkg/services/ngalert/store/responseactions/run_store.go`: `InsertRun` returning `ErrDuplicateEpisode` on `IsUniqueConstraintViolation` (no lookup before insert, research R2), `TransitionState(uid, from, to, patch)` as `UPDATE ... SET state=?, version=version+1 WHERE uid=? AND state=?` (data-model.md Run.state, Run.version; nothing leaves a final state), `Get`, and `List` filtered by readable folder UIDs (Run.folder_uid), rule, action, state, trigger, fingerprint, time range with newest-first cursor pagination
- [X] T018 [P] Add `TestIntegrationResponseActionsStore` in `pkg/services/ngalert/store/responseactions/store_test.go`: action CRUD, version conflict, name uniqueness, secure settings never present in `Get`, duplicate episode insert from concurrent goroutines yields exactly one row, CAS transitions with concurrent callers, final-state immutability (runs on the SQLite/MySQL/Postgres matrix)
- [X] T019 Create the service skeleton `pkg/services/ngalert/responseactions/service.go` (config, stores, secrets, logger `ngalert.response-actions`, metrics) and construct it in `pkg/services/ngalert/ngalert.go` only when the toggle and `enabled` are on (inert no-op implementation otherwise); add a `ProvideStore` Wire provider in `RAS` and run `make gen-go`
- [X] T020 Declare all authenticated routes and models from contracts/http-api.md §1–§5 in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, regenerate `pkg/services/ngalert/api/generated_base_api_response_actions.go` with the ngalert swagger tooling (`make swagger-gen`), add route permissions to `pkg/services/ngalert/api/authorization.go`, and create `pkg/services/ngalert/api/api_response_actions.go` with handlers that return 404 (`errutil`, messageId `alerting.responseActions.*`) when the feature is off; register the API in `pkg/services/ngalert/api/api.go` — Note: `generated_base_api_response_actions.go` was written in the generator's output format; the local go-swagger version rewrites unrelated parts of `spec.json`/`post.json`/`api.json`, so those were left unchanged for regeneration with the pinned toolchain.
- [X] T021 [P] Add the new `AccessControlAction` members to `public/app/types/accessControl.ts` and the `AlertingAction.ViewActions`, `ManageActions`, `ApproveRuns` abilities to `public/app/features/alerting/unified/hooks/useAbilities.ts`
- [X] T022 [P] Create TypeScript DTOs mirroring contracts/http-api.md (Action, ActionSpec, Run, Approval, Acknowledgement, error messageIds) in `public/app/features/alerting/unified/response-actions/types.ts` and the empty RTK Query slice `public/app/features/alerting/unified/response-actions/api/responseActionsApi.ts` built with `alertingApi.injectEndpoints`
- [X] T023 [P] Create MSW handler scaffolding and fixtures in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts` and register them in the alerting MSW handler index

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Automatic remediation through an external automation tool (Priority: P1) 🎯 MVP

**Goal**: Authors create and test HTTP actions; rule authors attach them in Automatic mode; each firing (and optionally resolve) episode runs the action exactly once per instance, even across HA replicas, with retries on transient failures.

**Independent Test**: Create an HTTP action targeting a test receiver, attach it in Automatic mode, make the rule fire for two instances on a 3-replica setup, and verify exactly one correctly rendered request per instance per episode and a run record for each (quickstart S1, S2).

### Tests for User Story 1 ⚠️

> Write these tests first and ensure they fail before implementation

- [X] T024 [P] [US1] Escaping and rendering table tests in `pkg/services/ngalert/responseactions/render/render_test.go`: label values with `/ ? # @ " \r \n` in path, query, header and JSON body positions; data in scheme/host/port refused without `allowedHostPattern` and accepted only when matching it; empty/relative URL fails; JSON body stays valid; body over 64 KiB fails with `render_error`; secure header values replaced by `[REDACTED]`
- [X] T025 [P] [US1] Outbound client tests in `pkg/services/ngalert/responseactions/httpexec/client_test.go` with `httptest` and `synctest`: default deny of `169.254.169.254` and `metadata.google.internal`, operator allow/deny lists, >3 redirects refused, https→http redirect refused, each redirect hop policy-checked, secure headers dropped on cross-host redirect, timeout, 4 KiB body capture with truncation flag
- [X] T026 [P] [US1] Dispatcher tests in `pkg/services/ngalert/responseactions/dispatcher_test.go`: one run per firing episode across repeated evaluations, new run after resolve→fire, resolve run only with `runOnResolve`, manual attachments ignored, duplicate-episode insert results in no execution, `OnTransitions` never blocks the caller
- [X] T027 [P] [US1] Executor tests in `pkg/services/ngalert/responseactions/executor_test.go` with `synctest`: automatic runs retried up to 2 more times on network error/5xx with 2s/8s backoff, no retries for manual/link/test triggers, accepted status code matching (`NNN`/`Nxx`), attempts recorded, one Info log line per run with no URL/header/body/secret (captured logger asserts a secret sentinel never appears)
- [X] T028 [P] [US1] HA exactly-once test `TestIntegrationResponseActionsHA` in `pkg/services/ngalert/responseactions/ha_test.go`: 3 schedulers sharing one DB, 1,000 episodes, injected restarts, asserting zero duplicate and zero missing runs (SC-002) — Note: implemented with 3 service instances sharing one SQL store, 1,000 episodes in batches and one instance restarting mid-way.
- [X] T029 [P] [US1] API integration tests `TestIntegrationResponseActionsLibrary` in `pkg/tests/api/alerting/api_response_actions_test.go`: action CRUD as Editor, Viewer read-only (403 on write), secure header returned only as `secureSet: true`, version conflict 409, delete of attached action 409 with visible rules + `hiddenCount`, Test endpoint (sample and instance source) recording a `trigger=test` run, 404 when the feature is off
- [X] T030 [P] [US1] Rule-path round-trip tests named `*ResponseActions*` in `pkg/services/ngalert/api/api_ruler_test.go`, `pkg/services/ngalert/api/api_provisioning_test.go`, `pkg/services/provisioning/alerting/rules_types_test.go` and `pkg/registry/apps/alerting/rules/alertrule/compat_test.go`, covering every validation row of contracts/rule-attachments.md and the feature-off behaviour (stored and returned, existence check skipped)
- [X] T031 [P] [US1] Frontend tests for the action list, editor (HTTP fields, secure header handling, inputs) and test drawer in `public/app/features/alerting/unified/response-actions/library/ActionEditorPage.test.tsx` and `public/app/features/alerting/unified/response-actions/library/ActionsListPage.test.tsx`
- [X] T032 [P] [US1] Frontend tests for the rule editor step (pick action, required inputs, mode, run-on-resolve default off and disabled for manual, hidden for recording rules) in `public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.test.tsx`

### Implementation for User Story 1

- [X] T033 [P] [US1] Implement template rendering with sentinel-substitution escaping (research R7) in `pkg/services/ngalert/responseactions/render/render.go`: template data `.Labels .Annotations .Values .RuleUID .RuleTitle .Inputs .ExternalURL .Status .StartsAt`; URL per data-model.md HTTPSettings.url and HTTPSettings.allowedHostPattern; headers per HTTPSettings.headers (narrowed here: rendered values containing CR, LF or NUL are refused); body per HTTPSettings.body and RenderedRequest.body
- [X] T034 [P] [US1] Implement redaction in `pkg/services/ngalert/responseactions/render/redact.go`: build the stored request per data-model.md RenderedRequest.url (userinfo password redacted) and RenderedRequest.headers, split out secure parts for Run.request_secure, and redact response headers per Run.response_headers
- [X] T035 [P] [US1] Implement the destination policy in `pkg/services/ngalert/responseactions/httpexec/policy.go`: built-in deny list, operator `allowed_destinations`/`denied_destinations` (CIDRs and host globs), host-glob check before dialing and resolved-IP check at dial time (research R8)
- [X] T036 [US1] Implement the outbound client in `pkg/services/ngalert/responseactions/httpexec/client.go`: dialer `Control` using T035, `CheckRedirect` rules, `http.ProxyFromEnvironment`, timeout from HTTPSettings.timeoutSeconds, body capture per Run.response_body (drain up to 1 MiB), status matching against HTTPSettings.acceptedStatusCodes (depends on T035)
- [X] T037 [US1] Implement action library operations in `pkg/services/ngalert/responseactions/actions.go`: Create/Update/Delete/Get/List enforcing `alert.actions:write`, secure header write semantics (set / keep with `secureSet` / remove) per data-model.md HTTPSettings.headers and Action.secure_settings, 409 on Action.version mismatch, delete refused while attached (via `ListRulesAttachingAction`, listing only rules the caller can read plus `hiddenCount`), `created_by`/`updated_by` from the caller
- [X] T038 [US1] Implement the executor in `pkg/services/ngalert/responseactions/executor.go`: bounded worker pool (`max_concurrent_runs`), `pending→running` CAS, HTTP execution through T036, retries for automatic runs only (FR-018), recording Run.attempts, Run.state, Run.state_reason, Run.error, Run.duration_ms, Run.response_status, `started_at`/`finished_at`, one Info log line per finished run and metric increments (contracts/configuration-rbac-observability.md §4–§5); leave a rate-cap hook interface that is a no-op until US7
- [X] T039 [US1] Implement Test in `pkg/services/ngalert/responseactions/test_run.go` for saved and unsaved actions (contracts/http-api.md §2): sample data or a real instance (rule read check, instance from current state), executed through T038 synchronously, recorded with Run.trigger `test`, Run.transition `none`, Run.episode_at in ns and Run.attachment_hash null
- [X] T040 [US1] Implement the dispatcher in `pkg/services/ngalert/responseactions/dispatcher.go`: `OnTransitions(ctx, rule, transitions)` filters automatic attachments (and `runOnResolve` per Attachment.runOnResolve for resolve transitions), builds runs with Run.trigger `automatic`, Run.transition, Run.episode_at from `FiredAt`/`ResolvedAt` in ms, Run.instance_fingerprint, Run.instance_labels, Run.attachment_hash, Run.requester_uid null and action snapshots (Run.action_name, Run.action_version, Run.rule_title, Run.folder_uid), inserts (losers stop on `ErrDuplicateEpisode`) and hands winners to the executor without blocking
- [X] T041 [US1] Pass the `StateTransitions` returned by `ProcessEvalResults` to the dispatcher in `pkg/services/ngalert/schedule/alert_rule.go` through a small interface on the scheduler config set in `pkg/services/ngalert/schedule/schedule.go` and `pkg/services/ngalert/ngalert.go`
- [X] T042 [US1] Implement the sweeper's interrupted-run pass (runs `running`/`approved` longer than `timeout×3+60s` → `failed` with Run.state_reason `interrupted`, never re-sent) in `pkg/services/ngalert/responseactions/sweeper.go`, run every 30s as an `errgroup` child in `AlertNG.Run` in `pkg/services/ngalert/ngalert.go`, with a `synctest` test in `pkg/services/ngalert/responseactions/sweeper_test.go`
- [X] T043 [US1] Implement attachment validation against the action store in `pkg/services/ngalert/responseactions/attachments.go` — Attachment.actionUid must exist in the org, Attachment.inputs keys must be declared and every ActionInput.required input without ActionInput.default must be present, 403 when the caller lacks `alert.actions:read` while changing attachments, skipped when the feature is off — and call it from the ruler API, provisioning service, file provisioning and rules app kind paths
- [X] T044 [US1] Add `response_actions` (`action_uid`, `mode`, `run_on_resolve`, `inputs`) to `PostableGrafanaRule`/`GettableGrafanaRule` in `pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`, validate/convert in `pkg/services/ngalert/api/validation/api_ruler_validation.go` and return it from `toGettableExtendedRuleNode` in `pkg/services/ngalert/api/api_ruler.go` (contracts/rule-attachments.md)
- [X] T045 [P] [US1] Add `responseActions` to `ProvisionedAlertRule` and `AlertRuleExport` (with `hcl:` tags for the `response_action` block) in `pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go`, convert in `pkg/services/ngalert/api/compat/compat.go`, and support HCL export in `pkg/services/ngalert/api/hcl/`
- [X] T046 [P] [US1] Add `responseActions` to `AlertRuleV1` and its mapping in `pkg/services/provisioning/alerting/rules_types.go`
- [X] T047 [P] [US1] Add `responseActions?: [...#ResponseActionAttachment]` to `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, run `make gen-apps`, and convert in `pkg/registry/apps/alerting/rules/alertrule/compat.go`
- [X] T048 [US1] Implement the action library and test handlers (contracts/http-api.md §1–§2) in `pkg/services/ngalert/api/api_response_actions.go`, mapping secure headers to `{value:"", secure:true, secureSet:true}`
- [X] T049 [P] [US1] Add `response_actions` to `RulerGrafanaRuleDTO.grafana_alert` in `public/app/types/unified-alerting-dto.ts`, `responseActions` to `RuleFormValues` in `public/app/features/alerting/unified/types/rule-form.ts`, its default in `public/app/features/alerting/unified/rule-editor/formDefaults.ts`, and the mappings in `public/app/features/alerting/unified/utils/rule-form.ts` and `public/app/features/alerting/unified/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts`
- [X] T050 [US1] Add list/get/create/update/delete/test endpoints with cache tags to `public/app/features/alerting/unified/response-actions/api/responseActionsApi.ts` and matching MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T051 [P] [US1] Create `public/app/features/alerting/unified/response-actions/library/ActionsListPage.tsx` (list, type filter, search, write actions gated by `ManageActions`)
- [X] T052 [US1] Create `public/app/features/alerting/unified/response-actions/library/ActionEditorPage.tsx` and the HTTP form under `public/app/features/alerting/unified/response-actions/library/ActionForm/` (method, URL, headers with secure toggle and "value set" indicator, body, accepted status codes, timeout, allowed host pattern, inputs editor) with client-side validation matching data-model.md HTTPSettings.method, HTTPSettings.timeoutSeconds, HTTPSettings.acceptedStatusCodes and ActionInput.name
- [X] T053 [US1] Create `public/app/features/alerting/unified/response-actions/library/ActionTestDrawer.tsx` (sample labels/annotations/values or a recent instance, inputs; shows rendered request with redaction, status, headers, body, error)
- [X] T054 [US1] Create `public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.tsx` (action picker, inputs, Automatic/Manual, "also run on resolve" default off; Grafana-managed alerting rules only) and add it after `NotificationsStep` in `public/app/features/alerting/unified/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`
- [X] T055 [US1] Add the Actions list/new/edit routes gated by `responseActionsEnabled()` in `public/app/features/alerting/routes.tsx` and the "Actions" nav entry gated by the toggle in `pkg/services/navtree/navtreeimpl/navtree.go` (backend PR)

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart S1, S2)

---

## Phase 4: User Story 2 - See exactly what ran and debug a failing action (Priority: P1)

**Goal**: Every run is inspectable (request as sent, redacted; response; attempts; error) by anyone who can read the rule, listed per instance, per rule and org-wide, exportable as curl, and removed after retention.

**Independent Test**: Trigger a run against a receiver returning 400; open it as Editor and as Viewer with folder read; verify all fields, redaction in run view, curl and logs; verify a user without folder access gets 404 and sees nothing in lists (quickstart S3).

### Tests for User Story 2 ⚠️

- [X] T056 [P] [US2] API integration tests `TestIntegrationResponseActionsRuns` in `pkg/tests/api/alerting/api_response_actions_runs_test.go`: list filters (rule, action, state, trigger, fingerprint, time) and cursor paging, folder filtering, 404 (not 403) for unreadable runs, no secure value anywhere in the JSON
- [X] T057 [P] [US2] Retention tests in `pkg/services/ngalert/store/responseactions/retention_test.go` (`TestIntegrationResponseActionsRetention`): runs older than retention deleted in batches of 1000 together with their approvals and old acknowledgements; newer rows untouched
- [X] T058 [P] [US2] Frontend tests in `public/app/features/alerting/unified/response-actions/runs/copyAsCurl.test.ts` (method, URL, headers, body quoting; redacted placeholders kept) and `public/app/features/alerting/unified/response-actions/runs/RunDetailsPage.test.tsx` / `RunsPage.test.tsx` (fields shown, filters, Viewer access)

### Implementation for User Story 2

- [X] T059 [US2] Implement `ListRuns`/`GetRun` in `pkg/services/ngalert/responseactions/runs.go`, filtering by readable folders via `AuthorizeReadRuns`, loading approvals, and mapping to the Run DTO of contracts/http-api.md §4 (redacted request only; Run.request_secure never read here)
- [X] T060 [US2] Implement the `GET /api/v1/ngalert/runs` and `GET /api/v1/ngalert/runs/{uid}` handlers in `pkg/services/ngalert/api/api_response_actions.go`
- [X] T061 [US2] Implement batched retention deletes (runs with their approvals, acknowledgements) in `pkg/services/ngalert/store/responseactions/retention.go` and register a "cleanup response action runs" job using `run_retention` in `pkg/services/cleanup/cleanup.go`
- [X] T062 [US2] Add runs list/get endpoints to `public/app/features/alerting/unified/response-actions/api/responseActionsApi.ts` and MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T063 [P] [US2] Create `public/app/features/alerting/unified/response-actions/runs/copyAsCurl.ts` building the command from the recorded (already redacted) request
- [X] T064 [P] [US2] Create `public/app/features/alerting/unified/response-actions/runs/RunsTable.tsx` (state, trigger, action, rule, instance, requester, duration) and `public/app/features/alerting/unified/response-actions/runs/RunsPage.tsx` (org-wide page with rule, action and state filters)
- [X] T065 [US2] Create `public/app/features/alerting/unified/response-actions/runs/RunRequestView.tsx` (request, response status/headers/body with truncation note, attempts, error) and `public/app/features/alerting/unified/response-actions/runs/RunDetailsPage.tsx` with a **Copy as curl** button (depends on T063)
- [X] T066 [US2] Add the `Runs` tab to the rule detail page in `public/app/features/alerting/unified/components/rule-viewer/activeTab.ts`, `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx` and new `public/app/features/alerting/unified/components/rule-viewer/tabs/Runs.tsx` (no last-run status in the rule list, FR-039)
- [X] T067 [US2] Show runs for the instance on its timeline in `public/app/features/alerting/unified/triage/instance-details/InstanceDetailsDrawer.tsx` (combined with existing state history on the client)
- [X] T068 [US2] Add the Runs list and run-detail routes in `public/app/features/alerting/routes.tsx` and the "Runs" nav entry in `pkg/services/navtree/navtreeimpl/navtree.go` (backend PR)

**Checkpoint**: User Stories 1 and 2 work independently (quickstart S3)

---

## Phase 5: User Story 3 - Manual runs with multi-person approval (Priority: P2)

**Goal**: Editors start manual runs from the instance; approval-required runs wait for a quorum of distinct eligible approvers, execute exactly once with the request approvers saw, and are rejected, expired or cancelled otherwise; approvers are notified.

**Independent Test**: Quorum-2 action attached manually; user A requests (cannot approve); B approves twice ("Already approved by you", count unchanged); C approves; the action executes exactly once and C sees the result; concurrent approvals on two replicas still execute once (quickstart S4).

### Tests for User Story 3 ⚠️

- [X] T069 [P] [US3] Store tests `TestIntegrationResponseActionsApprovals` in `pkg/services/ngalert/store/responseactions/approval_store_test.go`: duplicate approval reported as already-approved, quorum CAS with concurrent approvers yields exactly one `approved` transition (SC-005)
- [X] T070 [P] [US3] Service tests in `pkg/services/ngalert/responseactions/approvals_test.go` with `synctest`: requester refused, permission checked at approval time, reject by approver and withdrawal by requester, 2h expiry (sweeper and approve call), eager and lazy cancellation on action/attachment change, executed request equals the stored rendered request, automatic approval-required run with no requester
- [X] T071 [P] [US3] API integration tests `TestIntegrationResponseActionsManualRuns` in `pkg/tests/api/alerting/api_response_actions_approvals_test.go`: preview creates nothing, Viewer 403, non-manual attachment 404 `notAttached`, unknown instance 404 `instanceNotFound`, approve/reject error table of contracts/http-api.md §4
- [X] T072 [P] [US3] Frontend tests in `public/app/features/alerting/unified/response-actions/approvals/ApprovalPanel.test.tsx`, `public/app/features/alerting/unified/response-actions/runs/RunConfirmPage.test.tsx` and `public/app/features/alerting/unified/components/rules/AlertInstanceRunAction.test.tsx` (Viewer sees no Run/Approve/Reject; "Already approved by you"; result shown after quorum)

### Implementation for User Story 3

- [X] T073 [US3] Implement the approval store in `pkg/services/ngalert/store/responseactions/approval_store.go`: one transaction inserting the decision (data-model.md Approval.user_uid, Approval.user_login, Approval.decision, Approval.source, Approval.comment; unique violation → `alreadyApproved`) and the conditional quorum update against Run.quorum (research R4)
- [X] T074 [US3] Create pending runs for approval-required actions in `pkg/services/ngalert/responseactions/pending.go`, used by the dispatcher and manual runs: when Action.requires_approval, set Run.state `pending_approval`, Run.quorum from Action.approval_quorum, Run.expires_at, store the redacted Run.request and the encrypted Run.request_secure; the executor sends exactly the stored request and clears Run.request_secure on any final state (updates `executor.go` and `dispatcher.go`)
- [X] T075 [US3] Implement Approve/Reject in `pkg/services/ngalert/responseactions/approvals.go`: checks per data-model.md §4 Rules, lazy cancellation comparing Run.action_version and Run.attachment_hash with current values (Run.state_reason `action_changed`/`attachment_changed`), synchronous execution for the caller that reached quorum, `approvals_total{decision}` metric (depends on T073, T074)
- [X] T076 [US3] Implement eager cancellation `CancelPending(org, actionUID | ruleUID)` in `pkg/services/ngalert/responseactions/cancel.go`, call it from action update/delete in `actions.go` and after rule saves whose attachment hash changed or was removed in `pkg/services/ngalert/api/api_ruler.go` and the provisioning rule service `pkg/services/ngalert/provisioning/alert_rules.go`
- [X] T077 [US3] Add the expiry pass (`pending_approval` past Run.expires_at → `expired`) to `pkg/services/ngalert/responseactions/sweeper.go`
- [X] T078 [US3] Implement manual run preview/create in `pkg/services/ngalert/responseactions/manual_runs.go`: require `AuthorizeActOnInstance` and `alert.actions:read`, the action must be a manual attachment (Attachment.mode `manual`), find the instance in current state, Run.trigger `manual`, Run.transition `none`, Run.episode_at in ns, Run.requester_uid = caller; execute synchronously when no approval is needed
- [X] T079 [US3] Implement approval notifications in `pkg/services/ngalert/responseactions/approvalnotify/notify.go`: synthetic alert via `AlertsRouter` with the labels/annotations of research R16 (incl. `__responseActionRun__`), `EndsAt = expires_at`, and a resolved copy when the run leaves `pending_approval`
- [X] T080 [US3] Return `approval.eligibleApproverCount` from `GET /api/v1/ngalert/actions/{uid}` in `pkg/services/ngalert/responseactions/actions.go`
- [X] T081 [US3] Implement the preview, create, approve and reject handlers (contracts/http-api.md §3–§4) in `pkg/services/ngalert/api/api_response_actions.go`
- [X] T082 [US3] Add preview/create/approve/reject endpoints to `public/app/features/alerting/unified/response-actions/api/responseActionsApi.ts` and MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T083 [P] [US3] Add the approval section (Requires approval, quorum 1–3 per data-model.md Action.approval_quorum, warning when `eligibleApproverCount` < quorum) to `public/app/features/alerting/unified/response-actions/library/ActionForm/ApprovalSection.tsx` and include it in the action form
- [X] T084 [P] [US3] Create `public/app/features/alerting/unified/response-actions/approvals/ApprovalPanel.tsx` (approvals list, Approve/Reject gated by `ApproveRuns`, withdraw for requester, "Already approved by you", outcome after quorum) and render it in `RunDetailsPage.tsx`
- [X] T085 [US3] Create `public/app/features/alerting/unified/response-actions/runs/RunConfirmPage.tsx` for `/alerting/runs/new?rule=&action=&fp=&src=` (action, redacted rendered request, inputs, approval notice; creates the run only on Confirm) and add its route in `public/app/features/alerting/routes.tsx`
- [X] T086 [US3] Create `public/app/features/alerting/unified/components/rules/AlertInstanceRunAction.tsx` (Run action menu listing manual attachments, gated by instance-create permission) and add it next to `AlertInstanceSilenceAction` in `public/app/features/alerting/unified/components/rules/AlertInstancesTable.tsx` and in `public/app/features/alerting/unified/triage/instance-details/InstanceDetailsDrawer.tsx`

**Checkpoint**: Approvals work end to end (quickstart S4)

---

## Phase 6: User Story 4 - Acknowledge and silence from chat without a Grafana account (Priority: P2)

**Goal**: Notifications for rules with attachments carry signed Acknowledge / Silence 1h/4h/24h / Run buttons (and `responseLinks` in webhooks); opening a link changes nothing; Confirm performs Acknowledge or Silence anonymously; Run/Approve links send the user into Grafana.

**Independent Test**: Send notifications for a rule with an attachment to Slack, Teams, email and webhook; open a silence link anonymously, confirm, verify the silence; tamper with the token and verify refusal (quickstart S5).

**Depends on**: T005/T006 (upstream module change).

### Tests for User Story 4 ⚠️

- [X] T087 [P] [US4] Token tests in `pkg/services/ngalert/responseactions/links/token_test.go`: round trip, any changed byte or parameter → `invalid_signature`, expired by `link_lifetime` (synctest), cross-org refused, preview tokens refused, canonical JSON stability
- [X] T088 [P] [US4] Provider tests in `pkg/services/ngalert/responseactions/links/provider_test.go`: default link set and keys of contracts/response-links.md §2, one `run_<actionUid>` per manual attachment, no links when feature off / org disabled / rule without attachments, Approve/Reject links for `__responseActionRun__` alerts, Slack URL length ≤ 3,000 characters
- [X] T089 [P] [US4] Respond handler tests in `pkg/services/ngalert/responseactions/respond/handler_test.go`: GET changes nothing, every `reason` of contracts/response-links.md §5.1, confirm ack and silence for scopes `instance`/`rule`/`labels`, `silence_exists` on repeated confirm, `createdBy` text, `name` truncation/control-char stripping, run/approve/reject → `requires_login`, rate limit 429 per org and per IP (synctest)
- [X] T090 [P] [US4] Anonymous API integration test `TestIntegrationResponseActionsRespond` in `pkg/tests/api/alerting/api_response_actions_respond_test.go` (no session cookie; `/alerting/respond` HTML served without login; form posts refused)
- [X] T091 [P] [US4] Frontend tests in `public/app/features/alerting/unified/response-actions/respond/RespondPage.test.tsx`: describes the effect, nothing posted until Confirm, unverified-name note, each refusal reason with "open in Grafana" link, login redirect for run/approve

### Implementation for User Story 4

- [X] T092 [P] [US4] Implement the signer/verifier in `pkg/services/ngalert/responseactions/links/token.go` (HKDF key from `secret_key`, HMAC-SHA256, `hmac.Equal`, canonical payload `{v,o,r,f,op,p,iat}`) with parameter validation per data-model.md Response link.op, Response link.duration, Response link.scope, Response link.matchers, Response link.comment, Response link.action, Response link.run, Response link.src
- [X] T093 [P] [US4] Implement the per-org response-links-enabled getter with a 30s cache in `pkg/services/ngalert/responseactions/links/enabled.go`, reading data-model.md Org setting.response_links_enabled (NULL = enabled) through `pkg/services/ngalert/store/admin_configuration.go`
- [X] T094 [P] [US4] Implement the per-org `ruleUID → attachments` cache in `pkg/services/ngalert/responseactions/links/cache.go`, filled from the rule store and invalidated on rule changes
- [ ] T095 [US4] Implement `ResponseLinkProvider.Links` in `pkg/services/ngalert/responseactions/links/provider.go` (default links, Run links for manual attachments, Approve/Reject links for approval-request alerts, `src` from the integration type) and pass the provider in `GrafanaAlertmanagerOpts` in `pkg/services/ngalert/notifier/alertmanager.go` (depends on T092–T094) — **PARTIAL**: `Provider.Links` (default links, `run_<uid>` for manual attachments, Approve/Reject for `__responseActionRun__` alerts, `src`) is implemented, tested and wired to `AlertNG.ResponseLinks`; passing it in `GrafanaAlertmanagerOpts` needs the T005 field, which does not exist in the current `grafana/alerting` version.
- [X] T096 [P] [US4] Implement the acknowledgement store in `pkg/services/ngalert/store/responseactions/ack_store.go` (Insert, List by rule/fingerprint/time) with data-model.md Acknowledgement.actor_kind, Acknowledgement.actor_uid, Acknowledgement.actor_name, Acknowledgement.source and Acknowledgement.folder_uid
- [X] T097 [P] [US4] Implement the respond rate limiter (per-org and per-IP token buckets in an LRU with TTL, modeled on `pkg/registry/apis/provisioning/webhooks/ratelimit.go`) in `pkg/services/ngalert/responseactions/respond/ratelimit.go`
- [X] T098 [US4] Implement describe/confirm in `pkg/services/ngalert/responseactions/respond/handler.go`: re-validate everything on confirm, find the instance by fingerprint from current state, create silences via `MultiOrgAlertmanager.CreateSilence` with `createdBy` and the idempotency tag `[ra:<sha256(token)[:16]>]` (return an active silence carrying it, FR-034), enforce Response link.duration ≤ `max_link_silence_duration`, write acknowledgements, return redirects for run/approve/reject, increment `response_link_uses_total` (depends on T092, T096, T097)
- [X] T099 [US4] Register `GET /alerting/respond` without `reqSignedIn` before the `/alerting/*` wildcard and `GET/POST /api/alerting/respond` with `reqNoAuth` (JSON body only) in `pkg/api/api.go`
- [X] T100 [US4] Implement the logged-in acknowledgement endpoints (contracts/http-api.md §5; `AuthorizeActOnInstance` to create, `AuthorizeReadRuns` to list) in `pkg/services/ngalert/responseactions/acknowledgements.go` and `pkg/services/ngalert/api/api_response_actions.go`
- [X] T101 [US4] Add respond describe/confirm and acknowledgement endpoints to `public/app/features/alerting/unified/response-actions/api/responseActionsApi.ts` and MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`
- [X] T102 [US4] Create `public/app/features/alerting/unified/response-actions/respond/RespondPage.tsx` (operation, scope, matchers, duration, end time; optional name ≤ 64 chars marked unverified; Confirm; refusal reasons; login redirect) rendering all values as text, and add the route with `allowAnonymous: true, chromeless: true` in `public/app/features/alerting/routes.tsx`
- [X] T103 [US4] Show acknowledgements (with "via response link · unverified" for link actors) on the instance timeline in `public/app/features/alerting/unified/triage/instance-details/InstanceDetailsDrawer.tsx`, and pass `src` from followed links through `RunConfirmPage.tsx` and `ApprovalPanel.tsx`

**Checkpoint**: Chat responses work without an account (quickstart S5)

---

## Phase 7: User Story 5 - Grafana actions that keep working when people leave (Priority: P3)

**Goal**: *Create silence*, *Add annotation*, *Pause rule* and *Grafana API request* actions run under a per-org least-privilege Alerting actions identity, limited to the triggering rule/instance; only org admins author API requests.

**Independent Test**: Attach each built-in operation to rule R1 and fire it; verify effects are limited to R1 and attributed to `grafana-alerting-actions`; delete the author and verify actions still run; verify an Editor cannot create an API request action (quickstart S6).

### Tests for User Story 5 ⚠️

- [X] T104 [P] [US5] Operation tests in `pkg/services/ngalert/responseactions/grafanaops/grafanaops_test.go`: silence matchers limited to `__alert_rule_uid__` (+ instance labels for instance scope), annotation on the triggering rule only, pause only the triggering rule, API request path must start with `/api/` and host is fixed, attribution to the identity
- [X] T105 [P] [US5] Identity tests `TestIntegrationResponseActionsIdentity` in `pkg/services/ngalert/responseactions/identity/identity_test.go`: lazy creation with role None, creation race resolves to one account, recreation after manual deletion (logged), token rotation
- [X] T106 [P] [US5] API integration tests in `pkg/tests/api/alerting/api_response_actions_grafana_test.go`: Editor 403 creating/updating/deleting `api_request` actions, Admin allowed, actions keep running after the author is removed

### Implementation for User Story 5

- [X] T107 [US5] Implement the identity store and service in `pkg/services/ngalert/store/responseactions/identity_store.go` and `pkg/services/ngalert/responseactions/identity/identity.go`: service account `grafana-alerting-actions` with basic role None created lazily via `serviceaccounts.Service`, data-model.md Alerting actions identity.org_id (losers re-read), Alerting actions identity.service_account_id, Alerting actions identity.token_encrypted and Alerting actions identity.token_expires_at (1h tokens, rotated) — never granted Admin
- [X] T108 [P] [US5] Implement `create_silence` (data-model.md GrafanaSettings.silence) in `pkg/services/ngalert/responseactions/grafanaops/silence.go` via `MultiOrgAlertmanager.CreateSilence`
- [X] T109 [P] [US5] Implement `add_annotation` (data-model.md GrafanaSettings.annotation, text rendered with T033) in `pkg/services/ngalert/responseactions/grafanaops/annotation.go` via `annotations.Repository.Save`
- [X] T110 [P] [US5] Implement `pause_rule` in `pkg/services/ngalert/responseactions/grafanaops/pause.go` updating `is_paused` on the triggering rule only
- [X] T111 [US5] Implement `api_request` (data-model.md GrafanaSettings.apiRequest) in `pkg/services/ngalert/responseactions/grafanaops/apirequest.go` as a loopback call to `grafana_api_url` or the `root_url` origin with the identity token (depends on T107)
- [X] T112 [US5] Route `type=grafana` runs to `grafanaops` in `pkg/services/ngalert/responseactions/executor.go`, recording data-model.md RenderedRequest.grafana as the run request
- [X] T113 [US5] Enforce org Admin for create/update/delete of actions with GrafanaSettings.operation `api_request` in `pkg/services/ngalert/responseactions/actions.go`
- [X] T114 [US5] Add the Grafana action type to the action form (operation picker; silence scope/duration/comment; annotation text/tags; API request method/path/body, hidden for non-admins) in `public/app/features/alerting/unified/response-actions/library/ActionForm/GrafanaActionFields.tsx`, with tests in `GrafanaActionFields.test.tsx`

**Checkpoint**: Grafana actions work independently of user accounts (quickstart S6)

---

## Phase 8: User Story 6 - Team-specific response buttons in notification templates (Priority: P3)

**Goal**: Template authors produce signed custom links with `responseLink`; preview renders unusable preview links; invalid parameters render an error marker.

**Independent Test**: Add `responseLink` with `scope=labels` to a template, preview it (preview link), send a real notification and confirm the custom silence; a link whose matchers do not cover the alert cannot be produced or used (quickstart S7 steps 1–2).

**Depends on**: T005/T006 and US4's signer and respond endpoint (T092, T098).

### Tests for User Story 6 ⚠️

- [X] T115 [P] [US6] `Sign` tests in `pkg/services/ngalert/responseactions/links/sign_test.go`: every failure case of contracts/response-links.md §4 returns an error, valid parameters produce a verifiable token with exactly those parameters
- [ ] T116 [P] [US6] Template preview test in `pkg/services/ngalert/notifier/templates_test.go`: `responseLink` renders `.../alerting/respond?t=preview....` links — **BLOCKED (external)**: the `responseLink` template function is added by T005; `grafana/alerting` has no hook for extra template functions. Preview tokens are covered by `links/provider_test.go` (`TestProvider_PreviewLinksAreUnusable`) and `links/sign_test.go`.

### Implementation for User Story 6

- [X] T117 [US6] Implement `ResponseLinkProvider.Sign` in `pkg/services/ngalert/responseactions/links/provider.go`, validating data-model.md Response link.scope, Response link.matchers (narrowed here: matchers parsed from the comma-separated Alertmanager syntax), Response link.duration and Response link.action against the alert being rendered
- [ ] T118 [US6] Pass a preview-mode provider (`Preview() == true`, unsigned `preview.` tokens) to template testing in `pkg/services/ngalert/notifier/templates.go` — **BLOCKED (external)**: same dependency as T116; `Provider.PreviewProvider()` is implemented and ready to be passed once T005 lands.
- [X] T119 [US6] Show "Preview link: cannot be used" for `preview_link` in `public/app/features/alerting/unified/response-actions/respond/RespondPage.tsx`, with a test case in `RespondPage.test.tsx`

**Checkpoint**: Custom template links work (quickstart S7 steps 1–2)

---

## Phase 9: User Story 7 - Administrative control and safe operation (Priority: P3)

**Goal**: Org admins can disable response links; operators get a cluster-wide per-org execution cap; turning the feature off hides everything and makes attachments inert.

**Independent Test**: Disable links and verify old links are refused and new notifications have none; set the cap to 2 and fire 5 instances (2 succeeded, 3 rate-limited); turn the toggle off and verify no UI, 404 APIs and retained attachments (quickstart S5 step 6, S7 steps 3–5).

### Tests for User Story 7 ⚠️

- [X] T120 [P] [US7] Rate-cap tests `TestIntegrationResponseActionsRateCap` in `pkg/services/ngalert/store/responseactions/rate_store_test.go`: concurrent increments never exceed the cap, first-use insert race, window rollover
- [X] T121 [P] [US7] Feature-off and admin-switch API tests in `pkg/tests/api/alerting/api_response_actions_admin_test.go`: all endpoints 404 when off, attachments retained and returned, `responseLinksEnabled` default true and round trip, links refused with `links_disabled` after switching off
- [X] T122 [P] [US7] Frontend test for the settings switch in `public/app/features/alerting/unified/response-actions/settings/ResponseLinksSetting.test.tsx` (org admin only)

### Implementation for User Story 7

- [X] T123 [US7] Implement the rate store in `pkg/services/ngalert/store/responseactions/rate_store.go` with the conditional increment on data-model.md Rate window.count bounded by `max_executions_per_minute` keyed by Rate window.window_start (research R3)
- [X] T124 [US7] Plug the rate cap into the executor hook in `pkg/services/ngalert/responseactions/executor.go`: over-cap runs become `failed` with Run.state_reason `rate_limited`, nothing sent; add old-window deletion (>10 min) to `pkg/services/ngalert/responseactions/sweeper.go`
- [X] T125 [US7] Add `responseLinksEnabled` (optional on POST, defaults true on GET) to `pkg/services/ngalert/api/tooling/definitions/admin.go`, `pkg/services/ngalert/models/admin_configuration.go`, `pkg/services/ngalert/store/admin_configuration.go` and `pkg/services/ngalert/api/api_configuration.go`, persisting data-model.md Org setting.response_links_enabled and invalidating the T093 cache
- [X] T126 [US7] Verify and enforce feature-off inertness: dispatcher, link provider, respond endpoints and sweeper are no-ops, navtree entries hidden, in `pkg/services/ngalert/ngalert.go` and `pkg/services/ngalert/responseactions/service.go`
- [X] T127 [US7] Create `public/app/features/alerting/unified/response-actions/settings/ResponseLinksSetting.tsx` and register it through `public/app/features/alerting/unified/settings/extensions.ts`, using the admin config endpoint

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability completeness, security verification, i18n, E2E and validation

- [X] T128 [P] Register usage statistics (keys of contracts/configuration-rbac-observability.md §6) in `pkg/services/ngalert/responseactions/usagestats.go` via `usagestats.Service.RegisterMetricsFunc`, with a test in `usagestats_test.go`
- [X] T129 [P] Add a secret-leak test (SC-006) in `pkg/tests/api/alerting/api_response_actions_secrets_test.go` that sets a sentinel secure header and asserts it never appears in action/run/test API responses, captured logs or `/metrics`
- [X] T130 [P] Add the Playwright spec for stories 1–4 golden paths in `e2e-playwright/alerting-suite/response-actions.spec.ts` — Note: spec written; not executed here (needs a running Grafana with a firing instance).
- [X] T131 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [ ] T132 Replace the temporary `replace` in `go.mod` with the released `github.com/grafana/alerting` version — **BLOCKED (external)**: depends on T005/T006.
- [ ] T133 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and the integration suites on SQLite, MySQL and Postgres (`make test-go-integration-postgres`, `-mysql`) and fix findings — **PARTIAL**: `golangci-lint` (via `make golangci-lint GO_LINT_FILES=…`) on all changed backend packages reports 0 issues; `gofmt`/`go vet` clean; frontend `tsc --noEmit`, eslint and prettier clean on changed files; all integration suites pass on SQLite. MySQL/Postgres suites were not run (no database services in this environment). `TestOSSMigrationIDsGolden` fails until a human regenerates `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` (the test forbids agents from doing it).
- [X] T134 Run all quickstart.md scenarios S1–S7 in `specs/001-alert-response-actions/quickstart.md` and record results; then split the work into the backend and frontend PRs listed in research R20 and stop for human review before any `git push` — Results recorded in quickstart.md ("Validation results"); work is left in the working tree for human review, nothing pushed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies. T005 (upstream PR) should start immediately; only US4/US6 wait for it.
- **Foundational (Phase 2)**: depends on T001–T002; blocks all user stories.
- **US1 (Phase 3)**: after Foundational.
- **US2 (Phase 4)**: after Foundational; uses runs produced by US1 (or created directly in tests), so it is testable once any run can be recorded.
- **US3 (Phase 5)**: after US1 (executor, dispatcher, render) and benefits from US2 (run page hosts the approval panel).
- **US4 (Phase 6)**: after Foundational and T005/T006; Run/Approve buttons redirect into US3 pages, but Acknowledge/Silence are independent of US1–US3.
- **US5 (Phase 7)**: after US1 (executor and action library).
- **US6 (Phase 8)**: after US4 (signer, provider, respond endpoint).
- **US7 (Phase 9)**: rate cap after US1; admin switch after US4.
- **Polish (Phase 10)**: after the desired stories.

### Story Completion Order

```text
Setup → Foundational → US1 ─┬─► US2 ─► US3
                            ├─► US5
                            └─► US7 (rate cap)
Setup(T005,T006) + Foundational → US4 ─► US6
                                       └► US7 (admin switch)
```

### Within Each User Story

- Tests first and failing; then stores/models → services → API handlers → frontend API slice → UI → routes.
- Backend and frontend tasks of a story go into separate PRs.

### Parallel Opportunities

- Setup: T002, T003, T004, T005, T007 in parallel.
- Foundational: T009/T010, T013, T014, T015, T021, T022, T023 in parallel after T008.
- US1: all tests T024–T032 in parallel; T033, T034, T035 in parallel; rule paths T045, T046, T047 in parallel; frontend T049 and T051 in parallel with backend work.
- US2: T056–T058 in parallel; T063 and T064 in parallel.
- US3: T069–T072 in parallel; T083 and T084 in parallel.
- US4: T087–T091 in parallel; T092, T093, T094, T096, T097 in parallel.
- US5: T104–T106 in parallel; T108, T109, T110 in parallel.
- Once Foundational is done, US1 and US4 can be developed in parallel by different people.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Escaping table tests in pkg/services/ngalert/responseactions/render/render_test.go"
Task: "Outbound client tests in pkg/services/ngalert/responseactions/httpexec/client_test.go"
Task: "Dispatcher tests in pkg/services/ngalert/responseactions/dispatcher_test.go"
Task: "HA exactly-once test in pkg/services/ngalert/responseactions/ha_test.go"

# Independent building blocks together:
Task: "Rendering in pkg/services/ngalert/responseactions/render/render.go"
Task: "Redaction in pkg/services/ngalert/responseactions/render/redact.go"
Task: "Destination policy in pkg/services/ngalert/responseactions/httpexec/policy.go"

# Rule paths together:
Task: "Provisioning/export in pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go"
Task: "File provisioning in pkg/services/provisioning/alerting/rules_types.go"
Task: "App kind CUE in apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue"
```

## Parallel Example: User Story 4

```bash
Task: "Signer in pkg/services/ngalert/responseactions/links/token.go"
Task: "Enabled getter in pkg/services/ngalert/responseactions/links/enabled.go"
Task: "Attachment cache in pkg/services/ngalert/responseactions/links/cache.go"
Task: "Acknowledgement store in pkg/services/ngalert/store/responseactions/ack_store.go"
Task: "Rate limiter in pkg/services/ngalert/responseactions/respond/ratelimit.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (start T005 upstream right away) and Phase 2.
2. Complete Phase 3 (US1).
3. **Stop and validate**: quickstart S1 and S2, HA test T028.
4. Demo behind `alertingResponseActions`.

### Incremental Delivery

1. Setup + Foundational → foundation.
2. US1 → automatic remediation (MVP).
3. US2 → run records and debugging (completes the P1 scope).
4. US3 → manual runs and approvals; US4 → chat buttons (can run in parallel once the upstream module lands).
5. US5, US6, US7 → Grafana actions, custom template links, admin controls.
6. Polish → usage stats, secret-leak test, E2E, released module version.

### Parallel Team Strategy

- Developer A: US1 → US3 → US5 (engine track).
- Developer B: T005 upstream → US4 → US6 (links track).
- Developer C: frontend tasks of each story as their backend endpoints land; US2 UI; US7.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- Every task is behind `alertingResponseActions` and `[unified_alerting.response_actions] enabled`.
- Comments in code explain *why* only and never contain links (AGENTS.md).
- Commit after each task or logical group; do not push without human approval.
