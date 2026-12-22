---

description: "Task list for Alert Response Actions (Fix it from the alert)"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec's Independent Tests and SC-001/SC-005/SC-006 require automated verification, research R20 and quickstart.md name the test suites, and `AGENTS.md` requires tests for new functionality (Go: `testing/synctest` for time-based behaviour, `TestIntegration*` only for SQL-matrix tests; frontend: `frontend-testing-strategy` skill and `public/app/features/alerting/unified/TESTING.md`).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths

## Path Conventions

Grafana monorepo (web application). Backend in `pkg/`, `conf/`, `apps/`, `emails/`; frontend in `public/app/features/alerting/` and `packages/`; E2E in `e2e-playwright/`; docs in `docs/sources/`. One upstream change goes to the external `github.com/grafana/alerting` module (paths prefixed `github.com/grafana/alerting/`).

## Citation convention for data-model constraints

Constrained fields are cited as `data-model.md Entity.field` and are canonical there; tasks do not restate them. Entity names map to data-model.md sections: **Action** (§1 table), **ActionSpec** (§1 JSON, e.g. `ActionSpec.http.url`), **Attachment** (§2 `ResponseActionAttachment`), **Run** (§3 table), **CapturedRequest** (§3 JSON), **Approval** (§4), **Acknowledgement** (§5), **LinkKey** / **LinkRef** / **LinkUse** (§6), **OrgSettings** (§7), **RateWindow** (§9), **Audit** (§10).

## Decisions recorded during task generation

- Nobody was available for questions, so these were decided here:
  - Test tasks are included (rationale above).
  - The action library **store** is foundational (US2's buttons need a rule with an attachment, and attachment validation needs the store). The library **API, validation and UI** belong to US1.
  - Destination policy (FR-014, with defaults) and retries (FR-016) ship with US1 because they are part of every safe execution. US7 adds operator CIDR wiring tests, the rate cap (FR-017) and feature-off inertness. Until US7 lands, the executor calls a `RateLimiter` interface whose default allows everything.
  - Run listing and run read endpoints ship with US1 (the timeline needs them). US5 adds full filtering, cursor pagination, curl export, retention and the Runs pages.
  - The org-admin "links enabled" setting ships with US2 (US2-8). Identity permissions ship with US6. The audit read endpoint ships with US7.
  - The Terraform provider change (FR-010) is in an external repository and is tracked as a follow-up, not as a task here (plan.md "Open follow-ups").

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration, permissions and package skeleton that everything else builds on.

- [X] T001 Add the `alertingResponseActions` feature toggle (public preview, off, owner `grafanaAlertingSquad`, LegacyGo + LegacyFrontend) in pkg/services/featuremgmt/registry.go per contracts/configuration-and-permissions.md, then run `make gen-feature-toggles`
- [X] T002 [P] Add the `[unified_alerting.response_actions]` section with documented defaults to conf/defaults.ini and conf/sample.ini per contracts/configuration-and-permissions.md
- [X] T003 Parse `[unified_alerting.response_actions]` into `UnifiedAlertingResponseActionsSettings` with the startup validation rules from contracts/configuration-and-permissions.md in pkg/setting/setting_unified_alerting.go, with table tests for defaults and every invalid value in pkg/setting/setting_unified_alerting_test.go (depends on T002)
- [X] T004 [P] Add the unscoped actions `alert.actions:read`, `alert.actions:write`, `alert.actions:approve` in pkg/services/accesscontrol/models.go
- [X] T005 Add fixed roles `fixed:alerting.actions:reader|writer|approver` with their default grants, and include reader in `fixed:alerting:reader` and writer in `fixed:alerting:writer`, in pkg/services/ngalert/accesscontrol/roles.go (depends on T004)
- [X] T006 [P] Create the `responseactions` package skeleton: `Service` struct, `IsEnabled()` (toggle AND setting `enabled`), and `Run(ctx)` lifecycle stub for workers and the sweeper in pkg/services/ngalert/responseactions/service.go
- [X] T007 [P] Define and register the six response-action metrics (bounded labels only) on the ngalert registerer in pkg/services/ngalert/metrics/response_actions.go and pkg/services/ngalert/metrics/ngalert.go per contracts/configuration-and-permissions.md and contribute/backend/instrumentation.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, domain types, rule attachments in every rule format, API scaffolding, authorization helpers, masking and frontend client. Every story depends on this.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage and domain model

- [X] T008 Create migration `AddResponseActionsMigrations` with all ten tables, their columns, types and indexes, plus the nullable `response_actions` TEXT column on `alert_rule` and `alert_rule_version`, in pkg/services/sqlstore/migrations/ualert/response_actions_mig.go, and register it in pkg/services/sqlstore/migrations/migrations.go. Unique keys: data-model.md Action.uid, Action.name, Run.uid, Run.dedup_key, Approval.run_id + Approval.user_uid, LinkKey.kid, LinkRef.hash, LinkUse.jti, OrgSettings.org_id, RateWindow.window_start. Column types, sizes and nullability: data-model.md Action.name, Action.description, Action.type, Action.secure_origin, Action.requires_approval, Action.quorum, Action.created_by, Action.updated_by, Run.instance_fingerprint, Run.trigger, Run.transition, Run.state, Run.dedup_key, Run.error_code, Run.response_body, Run.expires_at, Approval.decision, Approval.source, Acknowledgement.actor_kind, Acknowledgement.actor_uid, Acknowledgement.unverified_name, Acknowledgement.link_jti, LinkKey.kid, LinkKey.revoked_at, OrgSettings.links_enabled, RateWindow.count, Audit.actor_kind, Audit.action
- [X] T009 [P] Add `TestIntegrationResponseActionsMigration` that checks every unique key from T008, including that two NULL `data-model.md Run.dedup_key` values do not conflict, in pkg/services/sqlstore/migrations/ualert/response_actions_mig_test.go
- [X] T010 [P] Define Go domain types and enums `Action`, `ActionSpec`, `ResponseActionAttachment`, `Run`, `CapturedRequest`, `Approval`, `Acknowledgement` in pkg/services/ngalert/models/response_actions.go. Enum values come from data-model.md Action.type, ActionSpec.inputs[].type, ActionSpec.http.method, ActionSpec.http.bodyType, ActionSpec.grafana.operation, ActionSpec.grafana.createSilence.scope, Attachment.mode, Run.trigger, Run.transition, Run.state, Run.error_code, Approval.decision, Approval.source, Acknowledgement.actor_kind, Audit.actor_kind, Audit.action
- [X] T011 Add `ResponseActions []ResponseActionAttachment` to `AlertRule`, include it in `Diff` and `Copy`, and add the `HasResponseActions` presence flag to `AlertRuleWithOptionals` handled in `PatchPartialAlertRule` (omitted keeps, `[]` clears), in pkg/services/ngalert/models/alert_rule.go, with tests in pkg/services/ngalert/models/alert_rule_test.go. Fields: data-model.md Attachment.actionUID, Attachment.mode, Attachment.runOnResolve, Attachment.inputs (depends on T010)
- [X] T012 Map the `response_actions` column for `alert_rule` and the `alert_rule_version` copy in pkg/services/ngalert/store/rules/models.go and serialize/deserialize it in pkg/services/ngalert/store/rules/compat.go, with a store test in pkg/services/ngalert/store/rules/alert_rule_test.go (depends on T008, T011)
- [X] T013 Implement action-library persistence on `DBstore` (create, get by uid, list with name/type filter, update with optimistic lock returning a version conflict, delete, list rules referencing an action UID) in pkg/services/ngalert/store/response_actions.go. Constraints: data-model.md Action.version, Action.name, Action.uid, Action.spec, Action.secure_settings, Action.secure_origin, Action.created_by, Action.updated_by (depends on T008, T010)
- [X] T014 [P] Add `TestIntegrationResponseActionStore` for CRUD, name uniqueness per org, version conflict and "referenced by rules" lookup in pkg/services/ngalert/store/response_actions_test.go (depends on T013)
- [X] T015 Implement org-settings get/upsert and audit insert/list/prune on `DBstore` in pkg/services/ngalert/store/response_action_links.go. Fields: data-model.md OrgSettings.links_enabled, OrgSettings.identity_permissions, OrgSettings.updated_by, Audit.actor_kind, Audit.actor_uid, Audit.action, Audit.target_kind, Audit.target_uid, Audit.details (depends on T008)
- [X] T016 [P] Implement the audit helper used by all stories (`RecordAudit(ctx, actor, action, target, details)`) in pkg/services/ngalert/responseactions/audit.go (depends on T015)

### Rule attachments in every rule format (FR-009, FR-010)

- [X] T017 Implement attachment validation (action exists in the rule's org, unique per rule, valid mode, required inputs satisfied after defaults, rejected on recording rules and data-source-managed rules, errors name the rule and `response_actions[i]`) in pkg/services/ngalert/responseactions/attachments.go, with unit tests in pkg/services/ngalert/responseactions/attachments_test.go. Fields: data-model.md Attachment.actionUID, Attachment.mode, Attachment.inputs, ActionSpec.inputs (depends on T011, T013)
- [X] T018 Call attachment validation from the rule save paths in pkg/services/ngalert/api/api_ruler.go and pkg/services/ngalert/provisioning/alert_rules.go; attachments are accepted and stored even when the feature is off (research R18) (depends on T017)
- [X] T019 Add `response_actions` to `PostableGrafanaRule` and `GettableGrafanaRule` in pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go and convert it (including the `HasResponseActions` presence flag) in pkg/services/ngalert/api/compat/compat.go per contracts/rule-attachments.md (depends on T011)
- [X] T020 [P] Add `response_actions` with JSON, YAML and HCL tags and `omitempty` to `ProvisionedAlertRule` and `AlertRuleExport` in pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go, and handle the HCL block in pkg/services/ngalert/api/hcl/hcl.go if the encoder needs it, per contracts/rule-attachments.md (depends on T011)
- [X] T021 [P] Add `response_actions` / `responseActions` (both spellings) to `AlertRuleV1` and its model mapping in pkg/services/provisioning/alerting/rules_types.go (depends on T011)
- [X] T022 [P] Add `#ResponseActionAttachment` and `spec.responseActions` to apps/alerting/rules/kinds/alertRule.cue, run `make gen-apps`, and convert the field in pkg/registry/apps/alerting/rules/alertrule/compat.go (depends on T011)
- [X] T023 Add round-trip tests `import_F(export_F(rule)) == rule` (restricted to attachments) for every format in pkg/services/ngalert/api/api_ruler_export_test.go, pkg/services/ngalert/api/compat/compat_test.go, pkg/services/provisioning/alerting/rules_types_test.go and pkg/registry/apps/alerting/rules/alertrule/compat_test.go, including byte-identical exports for rules without attachments (depends on T019–T022)

### API scaffolding, authorization and masking

- [X] T024 Declare every route and DTO from contracts/response-actions-api.md (authenticated `/api/v1/alerting/response-actions/...` and public `/api/alerting/response-links/...`) as Swagger definitions in pkg/services/ngalert/api/tooling/definitions/response_actions.go, then run `make swagger-gen` to produce pkg/services/ngalert/api/generated_base_api_response_actions.go and update public/api-merged.json
- [X] T025 Create the handler skeleton (all routes return `404` when `Service.IsEnabled()` is false, otherwise `501` until each story fills them in) in pkg/services/ngalert/api/api_response_actions.go, register it in pkg/services/ngalert/api/api.go, and map each route to its permission in pkg/services/ngalert/api/authorization.go per contracts/response-actions-api.md (depends on T024)
- [X] T026 [P] Implement `RuleResponseAccess` helpers: `AuthorizeRespond` (reuses the silence-create evaluator from pkg/services/ngalert/accesscontrol/silences.go), run visibility by rule-folder read using data-model.md Run.folder_uid, test-run visibility (`alert.actions:write`), and approver eligibility checks, in pkg/services/ngalert/accesscontrol/response_actions.go with tests in pkg/services/ngalert/accesscontrol/response_actions_test.go (depends on T005)
- [X] T027 [P] Implement `MaskHeaders` (secure headers plus the credential response-header deny list, literal `[REDACTED]`) per research R7 in pkg/services/ngalert/responseactions/secure.go, with tests in pkg/services/ngalert/responseactions/secure_test.go
- [X] T028 Construct the `responseactions.Service` with its dependencies (store, secrets, settings, featuremgmt, access control, HTTP client provider) in pkg/services/ngalert/ngalert.go, start `Service.Run` with the other ngalert background services, and run `make gen-go` if a Wire-reachable signature changed (depends on T006, T013, T025)

### Frontend foundation

- [X] T029 Regenerate the legacy RTKQ client with `pnpm generate-apis` so packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts contains the response-actions endpoints (depends on T024)
- [X] T030 Add `enhanceEndpoints` overrides with tags (`ResponseAction`, `ResponseActionRun`, `ResponseActionAck`, `ResponseActionSettings`) and invalidation in public/app/features/alerting/unified/api/responseActionsApi.ts (depends on T029)
- [X] T031 [P] Add form ↔ DTO types and mappers for actions and attachments in public/app/features/alerting/unified/types/responseActions.ts (depends on T029)
- [X] T032 [P] Add MSW handlers for every response-actions endpoint in public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts and register them in public/app/features/alerting/unified/mocks/server/all-handlers.ts (depends on T029)

**Checkpoint**: Foundation ready. Rules can carry attachments in every format; story work can start.

---

## Phase 3: User Story 1 - Define an HTTP action and run it automatically when an alert fires (Priority: P1) 🎯 MVP

**Goal**: Editors create HTTP actions with context-safe templates and secure headers, test them, attach them in Automatic mode, and the action runs exactly once per instance per firing episode (and once per resolution with run on resolve) across HA replicas, with the run on the instance timeline.

**Independent Test**: quickstart.md Scenario 1 plus `go test -run TestResponseActions_HA_ExactlyOnce ./pkg/services/ngalert/responseactions/...` (3 replicas, 1,000 episodes, 0 duplicates and 0 misses).

### Tests for User Story 1

> Write these first and make sure they fail before implementation.

- [X] T033 [P] [US1] Table tests with hostile label values for the renderer (URL path/query/authority escaping, templated host rules, CR/LF/NUL in headers, JSON-escaped body, body must parse as JSON, render-failure errors, placeholder whitelist) in pkg/services/ngalert/responseactions/render_test.go
- [X] T034 [P] [US1] Destination policy tests (IPv4, IPv6, IPv4-mapped IPv6, loopback, link-local and metadata addresses, unspecified, private ranges allowed, allow beats defaults, redirect hops, DNS rebinding through a fake resolver) in pkg/services/ngalert/responseactions/destination_policy_test.go
- [X] T035 [P] [US1] HTTP executor tests with `httptest` (accepted status codes, 4 KiB UTF-8-safe truncation flag, timeout, ≤ 5 redirects, secure headers dropped on cross-host redirect, redirects recorded, retry classification and backoff using `testing/synctest`) in pkg/services/ngalert/responseactions/executor_http_test.go
- [X] T036 [P] [US1] Action validation and library tests (every rule in data-model.md §1 "Validation rules", secure value write-only round trip, `409 secure_values_required` on origin change, delete refused while attached) in pkg/services/ngalert/responseactions/validation_test.go and pkg/services/ngalert/responseactions/library_test.go
- [X] T037 [P] [US1] Trigger tests (fire on Normal/Pending/NoData/Error → Alerting, no re-run while Alerting or Recovering, resolve only with run on resolve, new episode after resolve, dedup key composition) in pkg/services/ngalert/responseactions/trigger_test.go
- [X] T038 [P] [US1] `TestIntegrationResponseActionRuns_DedupConcurrent` (N goroutines with separate DB sessions insert the same dedup key; exactly one wins) and conditional `queued → running` transition tests in pkg/services/ngalert/store/response_action_runs_test.go
- [X] T039 [P] [US1] `TestResponseActions_HA_ExactlyOnce`: 3 schedulers/state managers sharing one DB, 1,000 episodes against an `httptest` target, asserting exactly one request per episode (SC-001) in pkg/services/ngalert/responseactions/ha_test.go
- [X] T040 [P] [US1] API tests for action CRUD, `secure: true` without value on every read, Test endpoint with sample and real instance, and `404` when disabled, in pkg/tests/api/alerting/api_response_actions_test.go

### Implementation for User Story 1

- [X] T041 [US1] Implement action validation in pkg/services/ngalert/responseactions/validation.go covering data-model.md Action.name, Action.description, Action.type, Action.requires_approval, Action.quorum, ActionSpec.inputs, ActionSpec.http.method, ActionSpec.http.url, ActionSpec.http.headers, ActionSpec.http.bodyType, ActionSpec.http.body, ActionSpec.http.acceptedStatusCodes, ActionSpec.http.timeoutSeconds, ActionSpec.http.retry (task-specific addition: the dry render uses the renderer from T043)
- [X] T042 [US1] Add secure-value encryption with `secrets.Service`, the keep/replace/delete update semantics, and origin binding (refuse with `409 secure_values_required` when the origin changes and not every secure value is re-supplied) in pkg/services/ngalert/responseactions/secure.go. Fields: data-model.md Action.secure_settings, Action.secure_origin (depends on T027)
- [X] T043 [P] [US1] Implement the context-safe renderer with parse-tree escaping (`__urlpath`, `__urlquery`, `__json`, `__header`) over the Grafana template kind and data `{Labels, Annotations, Values, RuleUID, RuleTitle, Inputs, ExternalURL}` per research R5 in pkg/services/ngalert/responseactions/render.go
- [X] T044 [P] [US1] Implement the destination policy as a `net.Dialer.Control` hook plus proxy-mode host checks, with defaults from research R6 and operator `outbound_allowed_cidrs`/`outbound_blocked_cidrs` from settings, in pkg/services/ngalert/responseactions/destination_policy.go
- [X] T045 [US1] Implement the HTTP executor on `github.com/grafana/alerting/http.NewTLSClient` with per-request deadline, `CheckRedirect` (≤ 5 hops, secure-header drop on host change, each hop checked), response capture and retry policy (research R15) in pkg/services/ngalert/responseactions/executor_http.go. Fields: data-model.md CapturedRequest.redirects, CapturedRequest.headers, Run.response_body, Run.response_truncated, Run.response_headers, Run.attempts, Run.error_code (depends on T043, T044)
- [X] T046 [US1] Implement the generic executor (dispatch by type, state transitions, `RateLimiter` interface with an allow-all default, metrics and the single info log line per finished run with no secrets) in pkg/services/ngalert/responseactions/executor.go (depends on T045)
- [X] T047 [US1] Implement the library service (create/get/list/update/delete, delete refused with the referencing rules, audit `action.create|update|delete`) in pkg/services/ngalert/responseactions/library.go (depends on T016, T041, T042)
- [X] T048 [US1] Implement run persistence on `DBstore`: insert with dedup key, conditional state updates (`WHERE state = <from>`), get by uid, list by rule/action/fingerprint with folder filtering, in pkg/services/ngalert/store/response_action_runs.go. Fields: data-model.md Run.uid, Run.dedup_key, Run.state, Run.trigger, Run.transition, Run.request, Run.folder_uid, Run.action_name, Run.rule_title, Run.instance_fingerprint, Run.instance_labels, Run.requester_name, Run.duration_ms, Run.started_at, Run.finished_at (depends on T008, T010)
- [X] T049 [US1] Implement run lifecycle (create `queued`, own-on-insert, move to `running`, execute, finish) and the bounded worker pool sized by `worker_concurrency` in pkg/services/ngalert/responseactions/runs.go and pkg/services/ngalert/responseactions/service.go (depends on T046, T048)
- [X] T050 [US1] Implement the scheduler trigger (`OnTransitions` non-blocking enqueue, fire/resolve detection, firing-episode identity from `FiredAt`, dedup key, unique-violation treated as deduplicated with metric) in pkg/services/ngalert/responseactions/trigger.go. Fields: data-model.md Run.dedup_key, Run.transition, Attachment.mode, Attachment.runOnResolve (depends on T049)
- [X] T051 [US1] Add the optional `ResponseActionTrigger` to `SchedulerCfg` in pkg/services/ngalert/schedule/schedule.go, call it after `ProcessEvalResults` succeeds in pkg/services/ngalert/schedule/alert_rule.go, and install it only when enabled in pkg/services/ngalert/ngalert.go (depends on T050)
- [X] T052 [US1] Implement the sweeper loop that marks `queued`/`running` runs older than `timeout × (retries + 1) + 2m` as `failed`/`interrupted` without re-executing, using `testing/synctest` in pkg/services/ngalert/responseactions/sweeper_test.go, in pkg/services/ngalert/responseactions/sweeper.go (depends on T048)
- [X] T053 [US1] Implement the Test function (draft or saved action, sample or real readable instance, stored secure values reused only when origin is unchanged, same execution path, recorded with trigger `test`, no retries) in pkg/services/ngalert/responseactions/library.go (depends on T047, T049)
- [X] T054 [US1] Fill in handlers for `GET/POST /actions`, `GET/PUT/DELETE /actions/{uid}`, `GET /actions/{uid}/attachments`, `POST /actions/test`, `GET /runs/{uid}` and `GET /runs?ruleUid&fingerprint` (rule-read filtered, test runs only with write) with the error shapes and `messageId`s from contracts/response-actions-api.md in pkg/services/ngalert/api/api_response_actions.go (depends on T047, T053, T026)
- [X] T055 [P] [US1] Add the *Response actions* nav item (`/alerting/response-actions`) gated on the toggle and `alert.actions:read` in pkg/services/navtree/navtreeimpl/navtree.go
- [X] T056 [US1] Add routes for the library and action editor (`/alerting/response-actions`, `/alerting/response-actions/new`, `/alerting/response-actions/:uid/edit`) gated on the toggle in public/app/features/alerting/routes.tsx
- [X] T057 [P] [US1] Build the library list page (search, type filter, empty state, delete with attachments shown) in public/app/features/alerting/unified/components/response-actions/ActionLibraryPage.tsx with tests in ActionLibraryPage.test.tsx
- [X] T058 [P] [US1] Build `SecureHeaderField` (configured/reset state, value never read back) and `InputsEditor` in public/app/features/alerting/unified/components/response-actions/SecureHeaderField.tsx and InputsEditor.tsx. Fields: data-model.md ActionSpec.http.headers, ActionSpec.inputs
- [X] T059 [US1] Build `HttpActionForm` (method, URL, headers, body type, body, accepted codes, timeout, retry opt-in, approval toggle and quorum) and `ActionEditorPage` (react-hook-form, create/update with version, `409` handling for version and secure values) in public/app/features/alerting/unified/components/response-actions/HttpActionForm.tsx and ActionEditorPage.tsx, with tests in ActionEditorPage.test.tsx. Fields: data-model.md ActionSpec.http.method, ActionSpec.http.bodyType, ActionSpec.http.timeoutSeconds, Action.quorum (depends on T058)
- [X] T060 [US1] Build the Test drawer (sample data or a real instance from a readable rule, shows status, headers and body in a code viewer, no `dangerouslySetInnerHTML`) in public/app/features/alerting/unified/components/response-actions/TestActionDrawer.tsx with tests in TestActionDrawer.test.tsx (depends on T059)
- [X] T061 [US1] Build the rule-editor `ResponseActionsStep` (pick library action, fill inputs, Automatic/Manual, run on resolve off by default; Grafana-managed rules only and toggle on) in public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.tsx, wire it after `NotificationsStep` in public/app/features/alerting/unified/components/rule-editor/alert-rule-form/AlertRuleForm.tsx, and map form values in public/app/features/alerting/unified/types/rule-form.ts and public/app/features/alerting/unified/utils/rule-form.ts, with tests in ResponseActionsStep.test.tsx. Fields: data-model.md Attachment.mode, Attachment.runOnResolve, Attachment.inputs
- [X] T062 [US1] Add `RunStateBadge` and show runs on the alert instance timeline in public/app/features/alerting/unified/components/response-actions/RunStateBadge.tsx and public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx, with tests in public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.test.tsx. Fields: data-model.md Run.state

**Checkpoint**: US1 is fully functional: actions can be created, tested, attached and run exactly once automatically.

---

## Phase 4: User Story 2 - Acknowledge and silence from chat without a Grafana account (Priority: P1)

**Goal**: Notifications for rules with attachments carry signed, expiring Acknowledge/Silence/Run buttons (Slack, Teams, email) and `responseLinks` (webhook). Ack and Silence are confirmed on a public page without login. Template authors can add custom links with `responseLink`. Org admins can turn links off.

**Independent Test**: quickstart.md Scenario 2 (webhook payload links, anonymous Silence 4h, replay, tamper, org kill switch).

**Depends on**: Foundational. Needs at least one attachment, created through the US1 API or directly with the store in tests.

### Upstream `github.com/grafana/alerting` (separate repository and PR, research R11)

- [ ] T063 [US2] Add `ResponseLinkProvider` and `ResponseButton`, `ExtendedAlert.ResponseLinks` (`omitempty`) and `ResponseButtons` (`json:"-"`), and the `responseLink` Grafana-kind template function (returns `""` with no provider) in github.com/grafana/alerting/templates/, with tests
- [ ] T064 [US2] Plumb `ResponseLinkProvider` through `GrafanaAlertmanagerOpts` into template data in github.com/grafana/alerting/notify/ (nil provider means no behaviour change), with tests
- [ ] T065 [US2] Render buttons per contracts/notification-payloads.md in github.com/grafana/alerting/receivers/webhook/v1 (per-alert `responseLinks`, top-level mirror for one alert), github.com/grafana/alerting/receivers/slack/v1 (`actions` blocks, 25-element and 5-alert caps, overflow context line) and github.com/grafana/alerting/receivers/teams/v1 (`Action.OpenUrl`), with payload tests proving unchanged output when no links exist
- [ ] T066 [US2] Bump `github.com/grafana/alerting` in go.mod/go.sum (and `make update-workspace` if needed) after T063–T065 merge upstream

### Tests for User Story 2

- [X] T067 [P] [US2] Signer tests: tamper each payload field, unknown and revoked `kid`, expired, `prv=true`, constant-time compare, `lref` switch above 2,000 characters, expiry using `testing/synctest`, in pkg/services/ngalert/responseactions/links/signer_test.go
- [X] T068 [P] [US2] Provider tests: default buttons and keys, run buttons only for manual attachments, slug rules and duplicate suffixes, nothing when disabled or org links off, `responseLink` parameter validation, in pkg/services/ngalert/responseactions/links/provider_test.go
- [X] T069 [P] [US2] Confirm tests: matchers per scope, duration default and cap, `createdBy`, comment format, replay returns the existing active silence, ack idempotent per `jti`, vanished instance, run/approve/reject refused with `loginRequired`, in pkg/services/ngalert/responseactions/links/confirm_test.go
- [X] T070 [P] [US2] Limiter tests (per-org and per-client buckets, LRU bound) with `testing/synctest` in pkg/services/ngalert/responseactions/links/limiter_test.go
- [X] T071 [P] [US2] API tests for anonymous inspect/confirm, `410 linkNoLongerValid`, `403 linksDisabled`, `429`, GET never changes state, key rotation invalidates links, in pkg/tests/api/alerting/api_response_links_test.go

### Implementation for User Story 2

- [X] T072 [US2] Add link key (insert-if-absent, rotate in one transaction), link ref upsert/prune, link use insert, and acknowledgement insert/list on `DBstore` in pkg/services/ngalert/store/response_action_links.go. Fields: data-model.md LinkKey.kid, LinkKey.encrypted_key, LinkKey.revoked_at, LinkRef.hash, LinkRef.last_used_at, LinkRef.labels, LinkUse.jti, LinkUse.operation, LinkUse.result_ref, LinkUse.actor_uid, LinkUse.unverified_name, LinkUse.client, Acknowledgement.instance_labels, Acknowledgement.actor_kind, Acknowledgement.actor_uid, Acknowledgement.unverified_name, Acknowledgement.link_jti (depends on T015)
- [X] T073 [US2] Implement key management (encrypted with `secrets.Service`, 60s cache, rotation) in pkg/services/ngalert/responseactions/links/keys.go (depends on T072)
- [X] T074 [US2] Implement the v1 token signer and verifier (payload and HMAC per contracts/response-links.md §2, generic refusal with debug-logged reason, all verification checks from research R10) in pkg/services/ngalert/responseactions/links/signer.go (depends on T073)
- [X] T075 [US2] Add the private `__response_actions__` annotation (manual actions `[{uid,name}]` or `[]`) for rules with attachments when enabled in `StateToPostableAlert` in pkg/services/ngalert/state/compat.go, strip it from user-visible output like other `__` annotations, with tests in pkg/services/ngalert/state/compat_test.go
- [X] T076 [US2] Implement `links.Provider` (`Buttons` and `Sign`, default and run buttons per contracts/response-links.md §3, `responseLink` params per §4) in pkg/services/ngalert/responseactions/links/provider.go (depends on T066, T074, T075)
- [ ] T077 [US2] Pass the provider into alerting opts in pkg/services/ngalert/notifier/alertmanager.go and pkg/services/ngalert/notifier/multiorg_alertmanager.go, and use a preview provider (`prv=true`) for template preview and test in pkg/services/ngalert/api/api_testing.go (depends on T076)
- [X] T078 [US2] Implement per-org and per-client token-bucket limiters (`golang.org/x/time/rate`, bounded LRU) in pkg/services/ngalert/responseactions/links/limiter.go
- [X] T079 [US2] Implement inspect and confirm (ack and silence via `notifier.SilenceService`, scope matchers, replay via link use, optional session identity, sanitized unverified name, link-use record, audit `link.silence|link.ack`, link-use metric) in pkg/services/ngalert/responseactions/links/confirm.go. Fields: data-model.md ActionSpec.grafana.createSilence.scope (the same scope values apply to link silences), LinkUse.jti, LinkUse.result_ref, Acknowledgement.unverified_name; task-specific narrowing: link silence duration is capped by `max_link_silence_duration` (FR-034) (depends on T072, T074, T078)
- [X] T080 [US2] Implement the public `POST /api/alerting/response-links/inspect|confirm` handlers (JSON only, rate limited, no sign-in required, optional session) in pkg/services/ngalert/api/api_response_links.go and register them without sign-in middleware in pkg/services/ngalert/api/api.go (depends on T079)
- [X] T081 [US2] Fill in `GET/PUT /settings` (org Admin, audited `links.toggle`), `GET/POST /acknowledgements` (rule read / respond) and `POST /admin/link-keys/rotate` (server admin) in pkg/services/ngalert/api/api_response_actions.go (depends on T072, T073)
- [X] T082 [P] [US2] Register the unauthenticated index route `/alerting/respond` served by `hs.Index` (like `/public-dashboards/:accessToken`) in pkg/api/api.go
- [ ] T083 [P] [US2] Render a response-button row per alert from `.ResponseButtons` in emails/templates/ng_alert_notification.mjml and emails/templates/ng_alert_notification.txt, then regenerate the built email HTML in public/emails/ with the existing email build (depends on T066)
- [X] T084 [US2] Build the public confirmation page (token from `#t=` with `?t=` fallback moved to the fragment via `history.replaceState`, inspect on load, optional unverified name, Confirm, result and error messages per contracts/response-links.md §5) in public/app/features/alerting/unified/components/response-actions/ResponseLinkConfirmPage.tsx with tests in ResponseLinkConfirmPage.test.tsx
- [X] T085 [US2] Register `/alerting/respond` with `allowAnonymous` and a chromeless layout in public/app/features/alerting/routes.tsx (depends on T084)
- [X] T086 [US2] Build the org-admin settings section with the "response buttons enabled" switch in public/app/features/alerting/unified/components/response-actions/settings/ResponseActionsSettings.tsx and add it to public/app/features/alerting/unified/Settings.tsx, with tests in ResponseActionsSettings.test.tsx. Fields: data-model.md OrgSettings.links_enabled

**Checkpoint**: US1 and US2 work independently: automatic runs, and anonymous ack/silence from any notification.

---

## Phase 5: User Story 3 - Run a manual action on demand (Priority: P2)

**Goal**: Users with respond permission run Manual attachments from the instance's **Run action** menu or from the notification **Run:** button after login; Viewers cannot.

**Independent Test**: quickstart.md Scenario 3.

**Depends on**: US1 (library and executor). The notification button path also uses US2's signer.

### Tests for User Story 3

- [X] T087 [P] [US3] API tests: Editor starts a manual run (trigger `manual`, requester set), `409 notAttachedManual`, Viewer gets `403` but sees runs, link-token path sets trigger `link` and requires session org match, in pkg/tests/api/alerting/api_response_actions_test.go
- [X] T088 [P] [US3] Unit test that a URL built from `{{ .Labels.service }}` and `{{ .Labels.namespace }}` reaches the right target in pkg/services/ngalert/responseactions/runs_test.go

### Implementation for User Story 3

- [X] T089 [US3] Implement `StartManualRun` (attachment must be manual, respond check, synchronous execution bounded by the action timeout, link-token variant verifying `op=run` and manual attachment) in pkg/services/ngalert/responseactions/runs.go. Fields: data-model.md Run.trigger, Run.requester_uid, Attachment.mode
- [X] T090 [US3] Fill in `POST /runs` (UI body and `linkToken` body) in pkg/services/ngalert/api/api_response_actions.go (depends on T089)
- [X] T091 [P] [US3] Build `RunActionMenu` (lists manual attachments, hidden without respond permission, shows the run result) in public/app/features/alerting/unified/components/response-actions/RunActionMenu.tsx with tests in RunActionMenu.test.tsx
- [X] T092 [US3] Add `RunActionMenu` to instance rows in public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx and public/app/features/alerting/unified/components/rules/AlertInstancesTable.tsx (depends on T091)
- [X] T093 [US3] Handle `op=run` on the confirmation page (redirect to `/login?redirectTo=` keeping the fragment, then show the action and Confirm, call `POST /runs` with `linkToken`) in public/app/features/alerting/unified/components/response-actions/ResponseLinkConfirmPage.tsx with tests (depends on T084)

**Checkpoint**: Manual runs work from Grafana and from notifications.

---

## Phase 6: User Story 4 - Production change behind multi-person approval (Priority: P2)

**Goal**: Approval-required actions create frozen *Pending approval* runs, approvers are notified with Approve/Reject, quorum triggers exactly one execution, rejection and 2h expiry stop the run.

**Independent Test**: quickstart.md Scenario 4 plus `TestIntegrationResponseActionApprovals_Concurrent` and `TestApprovalExpiry`.

**Depends on**: US1 and US3 (manual run requests). Approve/Reject buttons use US2's signer and provider.

### Tests for User Story 4

- [X] T094 [P] [US4] `TestIntegrationResponseActionApprovals_Concurrent` (same user twice at once, two users at quorum simultaneously, execution ownership exactly once) in pkg/services/ngalert/store/response_action_approvals_test.go
- [X] T095 [P] [US4] Approval service tests (self-approval refused, already approved message, not-pending returns current state, reject, frozen request executes after the action is edited, request_secure cleared at terminal state) and `TestApprovalExpiry` with `testing/synctest` in pkg/services/ngalert/responseactions/approvals_test.go
- [X] T096 [P] [US4] API tests for approve/reject outcomes and status codes from contracts/response-actions-api.md in pkg/tests/api/alerting/api_response_actions_test.go

### Implementation for User Story 4

- [X] T097 [US4] Implement the approve transaction (lock run where supported, state check, insert approval with unique-violation → already approved, increment count, conditional `pending_approval → approved`), reject and expire on `DBstore` in pkg/services/ngalert/store/response_action_approvals.go. Fields: data-model.md Approval.run_id, Approval.user_uid, Approval.user_login, Approval.decision, Approval.source, Run.approvals_count, Run.quorum, Run.state, Run.expires_at
- [X] T098 [US4] On run creation for approval-required actions, render and freeze the request (masked `request`, re-encrypted `request_secure`), set `pending_approval` and `expires_at`, and fail with `render_failed` instead of creating a pending run, in pkg/services/ngalert/responseactions/runs.go. Fields: data-model.md Run.request, Run.request_secure, Run.expires_at, Action.requires_approval, Action.quorum (depends on T089)
- [X] T099 [US4] Implement the approvals service (eligibility per data-model.md §4 "Eligibility", synchronous execution of the frozen request on quorum with a detached context, rate-cap consumption at execution, clear `request_secure` at terminal states, audit `run.approve|run.reject`, approvals metric) in pkg/services/ngalert/responseactions/approvals.go (depends on T097, T098)
- [X] T100 [US4] Post the synthetic approval-request alert (`__response_approval_run__` label, summary/description annotations, `endsAt=expires_at`) and resolve it when the run leaves `pending_approval`, in pkg/services/ngalert/responseactions/approvals.go, and render Approve/Reject buttons for such alerts in pkg/services/ngalert/responseactions/links/provider.go (depends on T099, T076)
- [X] T101 [US4] Add approval expiry (`pending_approval` past `expires_at` → `expired`) to pkg/services/ngalert/responseactions/sweeper.go (depends on T097, T052)
- [X] T102 [US4] Fill in `POST /runs/{uid}/approve` and `POST /runs/{uid}/reject` (UI and `linkToken`, source from token) in pkg/services/ngalert/api/api_response_actions.go (depends on T099)
- [X] T103 [P] [US4] Build `ApprovalPanel` (frozen request with masked secrets, approvals "n of quorum", Approve/Reject, "Already approved by you", current state when not pending, resolved-alert notice) in public/app/features/alerting/unified/components/response-actions/ApprovalPanel.tsx with tests in ApprovalPanel.test.tsx
- [X] T104 [US4] Handle `op=approve|reject` on the confirmation page with `ApprovalPanel` after login in public/app/features/alerting/unified/components/response-actions/ResponseLinkConfirmPage.tsx with tests (depends on T103, T093)

**Checkpoint**: Approval-gated actions execute exactly once at quorum and never below it.

---

## Phase 7: User Story 5 - See and debug exactly what ran (Priority: P2)

**Goal**: Full run records with masked secrets on the timeline, the rule's Runs tab and the Runs page, a run details page with Copy as curl, visible to rule readers only, removed after retention.

**Independent Test**: quickstart.md Scenario 5, plus SC-006 surface tests.

**Depends on**: US1 (runs exist).

### Tests for User Story 5

- [X] T105 [P] [US5] Curl export tests (`$GRAFANA_SECURE_<NAME>` placeholders, shell quoting, `400` for Grafana built-in operations) in pkg/services/ngalert/responseactions/curl_test.go
- [X] T106 [P] [US5] SC-006 test: a known secure value never appears in action reads, run reads, run listings, curl export or captured log output, in pkg/tests/api/alerting/api_response_actions_test.go and pkg/services/ngalert/responseactions/secure_test.go
- [X] T107 [P] [US5] `TestIntegrationResponseActionRetention` (runs and approvals deleted in batches, acknowledgements, link uses/refs, rate windows and audit pruned) in pkg/services/ngalert/store/response_action_runs_test.go
- [X] T108 [P] [US5] API tests for `GET /runs` filters (rule, action, repeatable state, trigger, from/to), cursor pagination, rule-read filtering and `403` on `GET /runs/{uid}` for unreadable rules in pkg/tests/api/alerting/api_response_actions_test.go

### Implementation for User Story 5

- [X] T109 [US5] Implement Copy-as-curl in pkg/services/ngalert/responseactions/curl.go. Fields: data-model.md CapturedRequest.headers, CapturedRequest.url
- [X] T110 [US5] Extend run listing with all filters and opaque cursor pagination (default 50, max 200) and add batched retention deletes (approvals first, then runs, acknowledgements, link uses/refs, rate windows, audit) in pkg/services/ngalert/store/response_action_runs.go and pkg/services/ngalert/store/response_action_links.go
- [X] T111 [US5] Run retention every 10 minutes using `run_history_retention`, `link_validity` and `audit_retention` in pkg/services/ngalert/responseactions/sweeper.go (depends on T110)
- [X] T112 [US5] Fill in `GET /runs` (full filters) and `GET /runs/{uid}/curl` in pkg/services/ngalert/api/api_response_actions.go (depends on T109, T110)
- [X] T113 [P] [US5] Add the *Runs* child nav item (`/alerting/response-actions/runs`) in pkg/services/navtree/navtreeimpl/navtree.go
- [X] T114 [P] [US5] Build `CopyAsCurlButton` in public/app/features/alerting/unified/components/response-actions/CopyAsCurlButton.tsx
- [X] T115 [US5] Build `RunDetailsPage` (action, rule, instance, trigger, requester, approvals via `ApprovalPanel` when US4 is present, state, request, response status/headers/body in a code viewer, truncation marker, duration, error, curl) in public/app/features/alerting/unified/components/response-actions/RunDetailsPage.tsx with tests in RunDetailsPage.test.tsx (depends on T114)
- [X] T116 [P] [US5] Build `RunsPage` (filter by rule, action, state; pagination) in public/app/features/alerting/unified/components/response-actions/RunsPage.tsx with tests in RunsPage.test.tsx
- [X] T117 [US5] Add the rule viewer *Runs* tab in public/app/features/alerting/unified/components/rule-viewer/tabs/Runs.tsx, register it in public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx and public/app/features/alerting/unified/components/rule-viewer/activeTab.ts, with tests in Runs.test.tsx
- [X] T118 [US5] Add routes `/alerting/response-actions/runs` and `/alerting/response-actions/runs/:uid` in public/app/features/alerting/routes.tsx (depends on T115, T116)
- [X] T119 [US5] Merge acknowledgements with runs and state history on the instance timeline in public/app/features/alerting/unified/components/rule-viewer/tabs/Instances.tsx with tests

**Checkpoint**: Every run is inspectable and reproducible without exposing secrets.

---

## Phase 8: User Story 6 - Grafana actions that act inside Grafana (Priority: P3)

**Goal**: Grafana actions (*Create silence*, *Add annotation*, *Pause rule*, *Grafana API request*) run as a least-privilege per-org identity with deny lists, independent of the author.

**Independent Test**: quickstart.md Scenario 6.

**Depends on**: US1 (library, executor, runs).

### Tests for User Story 6

- [X] T120 [P] [US6] Identity tests (lazy creation, base permissions, deny-listed grants refused, re-sync on grant) in pkg/services/ngalert/responseactions/identity_test.go
- [X] T121 [P] [US6] Grafana executor tests (each built-in operation, path normalization and every deny-list entry → `operation_restricted`, missing permission → `permission_denied`, author deleted still succeeds, `grafana_api_url` is the only policy exemption) in pkg/services/ngalert/responseactions/executor_grafana_test.go
- [X] T122 [P] [US6] API tests: Editor creating an `api_request` action gets `403`, Grafana Test with `confirm=false` returns a preview and changes nothing, identity endpoints are org-admin only, in pkg/tests/api/alerting/api_response_actions_test.go

### Implementation for User Story 6

- [X] T123 [US6] Implement the identity manager (`ExtSvcAccountsService.ManageExtSvcAccount` with slug `grafana-alerting-actions`, base permissions, deny list, `authn.Service.ResolveIdentity`, audit `identity.permissions.update`) in pkg/services/ngalert/responseactions/identity.go. Fields: data-model.md OrgSettings.identity_permissions
- [X] T124 [US6] Implement the Grafana executor (create silence, add annotation, pause rule via ngalert services as the identity; API request to `grafana_api_url` with path normalization and deny list) in pkg/services/ngalert/responseactions/executor_grafana.go and register it in executor.go. Fields: data-model.md ActionSpec.grafana.operation, ActionSpec.grafana.createSilence, ActionSpec.grafana.addAnnotation, ActionSpec.grafana.pauseRule, ActionSpec.grafana.apiRequest, CapturedRequest.details (depends on T123)
- [X] T125 [US6] Extend validation for Grafana actions and require org Admin for `api_request` on create, update and Test in pkg/services/ngalert/responseactions/validation.go and pkg/services/ngalert/responseactions/library.go. Fields: data-model.md ActionSpec.grafana.operation, ActionSpec.grafana.createSilence.duration, ActionSpec.grafana.createSilence.matchers, ActionSpec.grafana.apiRequest.path, ActionSpec.grafana.apiRequest.body
- [X] T126 [US6] Default `grafana_api_url` to the local listener from `[server]` settings in pkg/setting/setting_unified_alerting.go with a test in pkg/setting/setting_unified_alerting_test.go
- [X] T127 [US6] Fill in `GET /identity` and `PUT /identity/permissions` (`400 permissionNotGrantable`) in pkg/services/ngalert/api/api_response_actions.go (depends on T123)
- [X] T128 [P] [US6] Build `GrafanaActionForm` (operation picker and per-operation fields; API request only offered to org admins) in public/app/features/alerting/unified/components/response-actions/GrafanaActionForm.tsx, wire it into ActionEditorPage.tsx, and add the confirm-before-perform flow to TestActionDrawer.tsx, with tests in GrafanaActionForm.test.tsx
- [X] T129 [US6] Add identity permission management (base, granted, denied prefixes) to public/app/features/alerting/unified/components/response-actions/settings/ResponseActionsSettings.tsx with tests

**Checkpoint**: Grafana actions survive author removal and cannot escalate privileges.

---

## Phase 9: User Story 7 - Instance operator and org admin control (Priority: P3)

**Goal**: Cluster-wide per-org execution cap, operator destination policy, audit visibility, and complete inertness when the feature is off.

**Independent Test**: quickstart.md Scenario 7.

**Depends on**: US1 (executor). Feature-off checks also cover US2 buttons and the FE step when present.

### Tests for User Story 7

- [X] T130 [P] [US7] `TestIntegrationResponseActionRateWindow` (concurrent increments never exceed the limit, insert race, rate-limited runs recorded as `failed`/`rate_limited`) in pkg/services/ngalert/store/response_action_links_test.go
- [X] T131 [P] [US7] Feature-off API test (all response-actions routes `404`, no `responseLinks` in payloads, attachments still accepted, stored and exported) and destination-policy operator CIDR test (blocked destination recorded as `destination_blocked`, nothing sent) in pkg/tests/api/alerting/api_response_actions_test.go

### Implementation for User Story 7

- [X] T132 [US7] Implement the rate-window `UPDATE … WHERE count < limit` / insert / retry sequence on `DBstore` in pkg/services/ngalert/store/response_action_links.go. Fields: data-model.md RateWindow.window_start, RateWindow.count
- [X] T133 [US7] Implement the cluster-wide `RateLimiter` using `max_executions_per_minute` (tests and pending-approval runs do not consume capacity), plug it into executor.go in place of the allow-all default, and record the rate-limited metric, in pkg/services/ngalert/responseactions/ratelimit.go (depends on T132, T046)
- [X] T134 [US7] Fill in `GET /audit` (org Admin) in pkg/services/ngalert/api/api_response_actions.go
- [X] T135 [US7] Verify the feature-off path end to end: scheduler hook not installed, provider returns nothing, nav hidden, and add frontend tests that the rule-editor step and response-actions routes are hidden when the toggle is off in public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.test.tsx and public/app/features/alerting/unified/featureToggles.test.ts

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Docs, i18n, E2E, selectors, security review and validation across stories.

- [X] T136 [P] Write user docs (overview, HTTP and Grafana actions, attaching to rules, response links and `responseLink`, approvals, run history, configuration and permissions) in docs/sources/alerting/configure-notifications/response-actions/ following docs/AGENTS.md
- [X] T137 [P] Add `@grafana/e2e-selectors` for key controls (library, editor, Test, Response actions step, Run action menu, Approve/Reject, Confirm) in packages/grafana-e2e-selectors/src/selectors/pages.ts and wire `data-testid` in the components
- [X] T138 Add Playwright specs for create → test → attach and for anonymous link confirm in e2e-playwright/alerting-suite/response-actions.spec.ts (depends on T137)
- [X] T139 [P] Run `make i18n-extract` to update public/locales/en-US/grafana.json
- [X] T140 Security pass across pkg/services/ngalert/responseactions/ and public/app/features/alerting/unified/components/response-actions/: no secrets or bodies in logs, no `dangerouslySetInnerHTML`, parameterized SQL only, POST-only state changes, comments explain only *why* and contain no links
- [X] T141 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and the automated suites listed in quickstart.md "Automated suites", and fix failures
- [X] T142 Walk through quickstart.md Scenarios 1–7 against a local build and record any deviations in specs/001-alert-response-actions/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational. The upstream module tasks T063–T066 can start immediately (separate repository). Needs an existing attachment, which tests can create directly through the store.
- **US3 (Phase 5)**: depends on US1 (executor, runs). The link path uses US2's signer (T074).
- **US4 (Phase 6)**: depends on US1 and US3. Approve/Reject buttons use US2's provider (T076).
- **US5 (Phase 7)**: depends on US1. `ApprovalPanel` is embedded when US4 is done.
- **US6 (Phase 8)**: depends on US1.
- **US7 (Phase 9)**: depends on US1. Feature-off checks cover whichever of US2/FE pieces exist.
- **Polish (Phase 10)**: depends on the stories being shipped.

### Story completion order (graph)

```text
Setup → Foundational ─┬─► US1 ─┬─► US3 ─► US4
                      │        ├─► US5
                      │        ├─► US6
                      │        └─► US7
                      └─► US2 (upstream T063–T066 can start at once)
US2 ──(signer/provider)──► US3 link path, US4 buttons
All ─► Polish
```

### Delivery slices (from plan.md)

Upstream (T063–T065) → BE-1 (T001–T028) → BE-2 (US1 backend) → BE-3 (US1 trigger, US3/US4 backend) → BE-4 (US2 backend) → BE-5 (US6 backend) → FE-1 (T029–T032, US1 FE) → FE-2 (US3–US5 FE) → FE-3 (US2/US6 FE) → Docs. Frontend and backend tasks go into separate PRs (AGENTS.md).

### Within Each User Story

- Tests are written first and fail before implementation.
- Store before service, service before handlers, handlers before UI.
- Each story is complete before moving to the next priority when working sequentially.

### Parallel Opportunities

- Setup: T002, T004, T006, T007 in parallel.
- Foundational: T009, T010 in parallel after T008. T020, T021, T022 in parallel after T011. T026, T027 in parallel. T031, T032 in parallel after T029.
- US1: all tests T033–T040 in parallel. T043 and T044 in parallel. T055, T057, T058 in parallel with backend work.
- US2: upstream T063–T065 run alongside every Grafana-side phase. Tests T067–T071 in parallel. T078, T082, T083 in parallel.
- After US1, US5, US6 and US7 can be staffed in parallel. US2 can run alongside US1 from the start.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Renderer hostile-label tests in pkg/services/ngalert/responseactions/render_test.go"
Task: "Destination policy tests in pkg/services/ngalert/responseactions/destination_policy_test.go"
Task: "HTTP executor tests in pkg/services/ngalert/responseactions/executor_http_test.go"
Task: "Dedup concurrency integration test in pkg/services/ngalert/store/response_action_runs_test.go"
Task: "HA exactly-once test in pkg/services/ngalert/responseactions/ha_test.go"

# Independent implementation pieces together:
Task: "Context-safe renderer in pkg/services/ngalert/responseactions/render.go"
Task: "Destination policy in pkg/services/ngalert/responseactions/destination_policy.go"
Task: "Nav item in pkg/services/navtree/navtreeimpl/navtree.go"
Task: "ActionLibraryPage in public/app/features/alerting/unified/components/response-actions/ActionLibraryPage.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Signer tests in pkg/services/ngalert/responseactions/links/signer_test.go"
Task: "Provider tests in pkg/services/ngalert/responseactions/links/provider_test.go"
Task: "Confirm tests in pkg/services/ngalert/responseactions/links/confirm_test.go"
Task: "Index route /alerting/respond in pkg/api/api.go"
Task: "Email button row in emails/templates/ng_alert_notification.mjml"
```

## Parallel Example: User Story 4

```bash
Task: "Concurrent approvals integration test in pkg/services/ngalert/store/response_action_approvals_test.go"
Task: "Approval service and expiry tests in pkg/services/ngalert/responseactions/approvals_test.go"
Task: "ApprovalPanel in public/app/features/alerting/unified/components/response-actions/ApprovalPanel.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: quickstart.md Scenario 1 and `TestResponseActions_HA_ExactlyOnce`.
5. Demo behind the `alertingResponseActions` toggle.

### Incremental Delivery

1. Setup + Foundational → attachments stored and inert in every rule format.
2. US1 → automatic HTTP actions (MVP).
3. US2 → chat buttons and anonymous ack/silence (the second P1; start the upstream PR on day one because of the module bump).
4. US3 → manual runs. US4 → approvals. US5 → run debugging pages and retention.
5. US6 → Grafana actions. US7 → operator controls and rate cap.
6. Polish → docs, E2E, i18n, final validation.

### Parallel Team Strategy

1. The team completes Setup + Foundational together. One developer starts the upstream `grafana/alerting` PR (T063–T065) right away.
2. Then: developer A on US1, developer B on US2 (Grafana side), developer C on frontend foundation and US1 UI.
3. After US1: US3→US4 with one developer, US5, US6 and US7 with others.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories.
- Go time-based tests use `testing/synctest`; SQL-matrix tests are named `TestIntegration*`; other tests are plain unit tests.
- Run `make gen-go`, `make swagger-gen`, `make gen-apps`, `pnpm generate-apis` and `make i18n-extract` whenever their inputs change.
- Do not `git push` without explicit human approval (AGENTS.md Human Review Gates).
- Follow-up outside this repository: Terraform provider `response_actions` block and `grafana_alerting_response_action` resource (plan.md "Open follow-ups").

## Implementation Notes

Decisions and deviations recorded by `/speckit-implement`:

- **Blocked (left unchecked): T063–T066.** They change the external `github.com/grafana/alerting`
  module, which cannot be modified from this repository. The module bump (T066) waits for them.
- **Blocked (left unchecked): T077.** `links.Provider` and the preview provider are built and exposed as
  `AlertNG.ResponseLinkProvider`, but `GrafanaAlertmanagerOpts` has no field to receive them until
  T064 lands upstream.
- **Blocked (left unchecked): T083.** The email templates cannot render `.ResponseButtons` until the
  upstream template data (T063) provides it.
- **T024/T080:** routes are tagged `stable` in Swagger. The public `/api/alerting/response-links/inspect`
  and `/confirm` routes are registered by hand (no sign-in middleware) rather than through the
  generated API, because generated routes always pass through the authorization map.
- **T019/T020:** the rule-format fields were merged into `api.json`, `post.json`, `spec.json`,
  `public/api-merged.json` and both `openapi3.json` files from a fresh `make spec.json api.json post.json`
  run. Only the response-action additions were merged, because the local swagger tool also reorders
  unrelated definitions.
- **T039:** named `TestIntegrationResponseActions_HA_ExactlyOnce` because it needs the SQL store
  (AGENTS.md backend test classification). It drives three `Service` replicas through the same
  `automaticJobs`/`runAutomatic` path that `OnTransitions` uses, synchronously, so no time-based
  waits are needed.
- **T075:** the `__response_actions__` annotation is added in `schedule/alert_rule.go` (`send`), where
  the rule and the trigger are available, rather than inside `state.StateToPostableAlert`.
- **T123:** the identity is a per-org service account (`extsvc-grafana-alerting-actions`) managed with
  `serviceaccounts.Service` and `accesscontrol.Service.SaveExternalServiceRole` instead of
  `ExtSvcAccountsService.ManageExtSvcAccount`, which is only available behind the
  `externalServiceAccounts` toggle. Built-in operations use an in-process requester with the identity's
  permissions; Grafana API requests use a short-lived token of the service account.
- **T124:** Grafana API request actions never follow redirects, because a redirect target would bypass
  the API path deny list. Paths are decoded until stable (at most 6 levels) before the deny-list check.
- **T051/T028:** the scheduler trigger is installed only when the feature is enabled. Rule fingerprints
  in the scheduler registry deliberately ignore attachments, so editing attachments does not reset
  alert states and re-run automatic actions.
- **T095:** a requester who tries to approve a run that is no longer pending gets the run's current
  state instead of the self-approval error.
- **T135:** the frontend reads the toggle from `config.featureToggles`, because the OpenFeature flag typing
  does not include legacy-only toggles.
- **T138:** the Playwright spec typechecks but was not run here; it needs the e2e server harness.
- **T141:** `make lint-go-diff` plus `golangci-lint` on the new packages report 0 issues; jest, `tsc`,
  ESLint and Prettier pass on the changed frontend files. The Go API tests in `pkg/tests/api/alerting`
  need the plugin workspace `node_modules` folders moved aside locally (see quickstart.md).
- **T142:** scenarios were validated through the automated suites; deviations are recorded in
  quickstart.md.

