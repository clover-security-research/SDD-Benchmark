---

description: "Task list for Alert Response Actions (\"Fix it from the alert\")"
---

# Tasks: Alert Response Actions ("Fix it from the alert")

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's success criteria SC-002, SC-004, SC-005, SC-006 and SC-010 must be "verified by automated tests", plan.md (Testing) and research.md R16 define the test suites, and the repository's AGENTS.md requires tests for new functionality (Go: `testing/synctest` instead of sleeps, `TestIntegration*` only where the SQL matrix is needed; frontend: the `frontend-testing-strategy` skill and `public/app/features/alerting/unified/TESTING.md`). Write each story's tests before its implementation and check that they fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Each story keeps backend (Go) and frontend (TS) tasks apart, because AGENTS.md requires separate backend and frontend PRs (see plan.md "Delivery slices").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Every task names its exact file path(s)
- Constraint citations of the form `data-model.md Entity.field` point to the canonical definition in [data-model.md](./data-model.md). Do not restate those constraints; implement them as defined there.

## Path Conventions

Grafana monorepo (web service + web application), paths are repository-relative:

- Backend: `pkg/services/ngalert/responseactions/` (new tree, abbreviated below as `RA/`), `pkg/services/ngalert/...`, `pkg/services/sqlstore/migrations/ualert/`, `pkg/setting/`, `conf/`
- Frontend: `public/app/features/alerting/unified/` (abbreviated below as `UA/`), `public/app/features/alerting/routes.tsx`, `public/app/types/accessControl.ts`
- External module: `github.com/grafana/alerting` (separate upstream PR, then a `go.mod` bump)
- Tests: Go tests sit next to the code (`*_test.go`); API integration tests in `pkg/tests/api/alerting/`; frontend tests next to the component (`*.test.tsx`); E2E in `e2e-playwright/alerting-suite/`

`RA/` = `pkg/services/ngalert/responseactions/` and `UA/` = `public/app/features/alerting/unified/` in every task below.

## Decisions made while generating tasks (no stakeholder available)

- **Tests included** (see above).
- **Rule attachment plumbing is foundational.** US1, US2 and US3 all need a rule with an attachment, so the model field, column, rule-store conversions and ruler API field (contracts/rule-attachments.md, "Ruler API") are in Phase 2. US6 keeps the remaining surfaces (provisioning, export/HCL, file provisioning, k8s resource, cloud migration), run-on-resolve, delete refusal, and the rule-editor UI step.
- **The Alerting actions service account bootstrap is foundational**, because US2 (link silences, FR-042) and US5 (Grafana actions, FR-040) both need it. US5 adds the loopback token and the Grafana operations.
- **Run visibility (FR-046) is built into the runs API from the start (US1)**, because it is a security property, not a US4 feature. US4 adds the run list/detail pages, Copy as curl, the rule Runs tab, latest-run status and retention.
- **The run detail page lives in US4.** US3's approval panel mounts into it, so the US3 frontend depends on the US4 frontend page (noted under Dependencies). The US3 backend does not.
- **Firing-only dispatch in US1; resolve dispatch in US6** (FR-010 / US6-AS2), so US1 stays the smallest exactly-once slice.

## Decisions made during implementation (no stakeholder available)

- **T024 dedupe insert**: `InsertAutomaticRun` checks for an earlier run of the episode within the lookback window and inserts in the same transaction, instead of a single `INSERT ... SELECT ... WHERE NOT EXISTS`, because the statement form isn't portable across SQLite, MySQL and PostgreSQL with xorm. `UNIQUE(org_id, dedupe_key)` stays the final guard. Known gap: two replicas that see the same episode with *different* `FiredAt` timestamps and insert in parallel can both win (the HA test covers identical timestamps and late replicas).
- **Executor permissions in OSS**: `SyncUserRoles` is a no-op in OSS, so the Alerting actions service account requester gets the `fixed:alerting.actions:executor` permissions in process (`RA/identity`), in addition to the role assignment.
- **Instance fingerprint in links**: the Prometheus label-set fingerprint of the instance labels without `__`-prefixed labels (`links.Fingerprint`); run lookup accepts either the state cache ID or this fingerprint.
- **Manual runs** accept the instance by `instanceFingerprint` or by `instanceLabels`, because the UI has labels at hand.
- **File provisioning** validates attachment references only (actions exist, inputs valid), not the provisioning identity's `alert.actions:read`, through `responseactions.ReferenceValidator`. Provisioning API and ruler API saves also check the permission.
- **T136 scope**: `make gen-go`, `make swagger-gen` (merged additively, because a local regeneration produced unrelated churn), the alerting-rules part of `make gen-apps`, `golangci-lint` on every changed Go package, full `pnpm typecheck`, and ESLint/Prettier on changed frontend and docs files. The repository-wide `make lint-go` and `pnpm lint` weren't run.
- **Response links in notifications are blocked on upstream**: `github.com/grafana/alerting` has no `ResponseLinkProvider` hook in `templates.Config` or `GrafanaAlertmanagerOpts`, so T058–T060, T072 and T073 can't be done in this repository. The provider (`RA/links/provider.go`) is implemented against the planned interface and tested, and the docs page states the limitation. Follow-ups: T138–T140.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, operator settings and package layout

- [X] T001 Add the `alertingResponseActions` feature toggle (Stage `FeatureStagePublicPreview`, Owner `grafanaAlertingSquad`, `Expression: "false"`, `Generate{Go: true, React: true}`, per research.md R14) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` and commit the generated files
- [X] T002 [P] Add the `[unified_alerting.response_actions]` section with the defaults from data-model.md `Configuration.enabled`, `Configuration.run_retention`, `Configuration.max_executions_per_minute`, `Configuration.link_validity`, `Configuration.max_link_silence_duration`, `Configuration.blocked_networks`, `Configuration.executor_workers` and `Configuration.link_rate_limit_per_minute` to `conf/defaults.ini` and as commented-out entries to `conf/sample.ini`
- [X] T003 Parse the section into a new `UnifiedAlertingResponseActionsSettings` struct on `UnifiedAlertingSettings`, enforcing the validation column of data-model.md `Configuration.run_retention`, `Configuration.max_executions_per_minute`, `Configuration.link_validity`, `Configuration.max_link_silence_duration`, `Configuration.blocked_networks` (parse into `[]netip.Prefix`), `Configuration.executor_workers` and `Configuration.link_rate_limit_per_minute`, in `pkg/setting/setting_unified_alerting.go`; table-driven tests for defaults and every invalid value in `pkg/setting/setting_unified_alerting_test.go`
- [X] T004 [P] Create the backend package tree with a `doc.go` per package stating its responsibility (research.md R1): `RA/models/`, `RA/store/`, `RA/templating/`, `RA/executor/`, `RA/identity/`, `RA/dispatcher/`, `RA/approvals/`, `RA/links/`
- [X] T005 [P] Add `AlertingActionsRead = 'alert.actions:read'`, `AlertingActionsWrite = 'alert.actions:write'`, `AlertingActionsApprove = 'alert.actions:approve'` and `AlertingActionsSettingsWrite = 'alert.actions.settings:write'` to the `AccessControlAction` enum in `public/app/types/accessControl.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: RBAC, schema, domain models, store, rule attachment field, service shell, metrics, service-account identity and API/FE skeletons that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### RBAC

- [X] T006 Add `ActionAlertingActionsRead`, `ActionAlertingActionsWrite`, `ActionAlertingActionsApprove` and `ActionAlertingActionsSettingsWrite` constants (research.md R14) in `pkg/services/accesscontrol/models.go`
- [X] T007 Add fixed roles `fixed:alerting.actions:reader` (Viewer), `fixed:alerting.actions:writer` (Editor), `fixed:alerting.actions:approver` (Admin) and `fixed:alerting.actions:executor` (no basic role; permissions from research.md R7), add reader/writer to the aggregate `fixed:alerting:reader`/`writer`/`admin` roles and approver to `fixed:alerting:admin` only, and grant `alert.actions.settings:write` to Admin, in `pkg/services/ngalert/accesscontrol/roles.go`
- [X] T008 Regenerate the role snapshots in `pkg/services/ngalert/accesscontrol/testdata/*.snapshot.json` and make `go test ./pkg/services/ngalert/accesscontrol/` pass

### Schema (migrations)

- [X] T009 Create `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go` with `AddResponseActionsMigrations(mg)` that adds, one `mg.AddMigration` per table and per index, the tables and indexes for data-model.md `Action` (all columns, `Action.version` default 1, `Action.approval_quorum` default 0, both UNIQUE indexes), `Run` (all columns including `Run.dedupe_key`, `Run.episode_ts`, `Run.response_body`, `Run.error`, `Run.version`, and all nine indexes, with UNIQUE `(org_id, dedupe_key)`), `Approval` (UNIQUE `(run_id, user_uid)`), `Acknowledgement`, `Response link use` (UNIQUE `(org_id, jti, operation)`), `Alerting actions service account` (PK `org_id`) and `Org settings` (`Org settings.response_links_enabled` default true)
- [X] T010 [P] Create `pkg/services/sqlstore/migrations/ualert/rule_response_actions_mig.go` with `AddRuleResponseActionsColumns(mg)` adding the nullable `response_actions` MEDIUMTEXT column to `alert_rule` and `alert_rule_version` (data-model.md "Action attachment", Storage)
- [X] T011 Register both migrations after the current last ualert call in `pkg/services/sqlstore/migrations/migrations.go`, and add a migration smoke test in `pkg/services/sqlstore/migrations/ualert/response_actions_mig_test.go`

### Domain models

- [X] T012 [P] Create `Action`, `Input`, `HTTPSettings`, `GrafanaSettings`, `ActionSpec` (API create/update shape with secure header values) and `Action.Validate()` in `RA/models/action.go`, enforcing data-model.md `Action.name`, `Action.description`, `Action.type`, `Action.approval_quorum` (tied to `Action.approval_required`), `Input.name`, `Input.type`, `Input.default`, `HTTPSettings.method`, `HTTPSettings.url`, `HTTPSettings.headers`, `HTTPSettings.body`, `HTTPSettings.acceptedStatusCodes`, `HTTPSettings.timeoutSeconds`, `HTTPSettings.allowedDestinations`, `GrafanaSettings.operation`, `GrafanaSettings.silence`, `GrafanaSettings.annotation`, `GrafanaSettings.pauseRule` and `GrafanaSettings.apiRequest`; validation errors map to the `400` messageIds in contracts/actions-api.md (`invalidURLTemplate`, `noAllowedDestinations`, `invalidDestinationPattern`, `timeoutOutOfRange`, `invalidAcceptedCodes`, `duplicateInputName`, `invalidQuorum`, `invalidGrafanaOperation`, `invalidApiPath`); `GrafanaSettings.apiRequest` validation additionally rejects `/api/serviceaccounts`, `/api/auth/keys` and `/api/user/auth-tokens` prefixes (task-specific narrowing from research.md R7)
- [X] T013 [P] Create `Run`, `RunSummary`, the state/trigger/requester/transition/reason constants and the allowed-transition table from the data-model.md "Run state machine" in `RA/models/run.go`, with field constraints from data-model.md `Run.transition`, `Run.trigger`, `Run.requester_type`, `Run.state`, `Run.reason`, `Run.response_body`, `Run.response_truncated` and `Run.error`, plus `DedupeKey(ruleUID, actionUID, fingerprint, transition, episodeTS)` per data-model.md `Run.dedupe_key` and research.md R5
- [X] T014 [P] Create `RecordedRequest`, `RecordedHeader` and `NewRecordedRequest(raw, secureHeaderNames)` as the only constructor (unexported fields, always redacts secure header values to `[REDACTED]` and URL userinfo to `REDACTED@`), plus `RedactResponseHeaders()` with the denylist from contracts/runs-api.md "Redaction rules" and a UTF-8-safe `TruncateBody(4096)`, in `RA/models/recorded_request.go`, per data-model.md `RecordedRequest.url`, `RecordedRequest.headers`, `RecordedRequest.body` and `Run.response_headers`
- [X] T015 [P] Create `Approval`, `Acknowledgement`, `LinkUse`, `OrgSettings` and `ServiceAccountRecord` types in `RA/models/approval.go` and `RA/models/acknowledgement.go`, per data-model.md `Approval.decision`, `Approval.source`, `Acknowledgement.kind`, `Acknowledgement.actor_type`, `Acknowledgement.display_name` (sanitizer: trim, strip control characters), `Response link use.operation` and `Org settings.response_links_enabled`
- [X] T016 [P] Create the `errutil` errors with `alerting.responseActions.<reason>` and `alerting.responseLinks.<reason>` messageIds and status codes from contracts/actions-api.md, contracts/runs-api.md and contracts/response-links.md in `RA/models/errors.go`
- [X] T017 [P] Unit tests for action validation (every rule above, valid and invalid), state-transition table, dedupe key stability, and redaction (secure header, userinfo, every denylisted response header, UTF-8 truncation boundary) in `RA/models/action_test.go`, `RA/models/run_test.go` and `RA/models/recorded_request_test.go`

### Rule attachment field (shared by US1, US2, US3, US6)

- [X] T018 Add `ResponseActionAttachment` and `AlertRule.ResponseActions`, include it in `AlertRule.Copy()`, and add structural validation (count limit, no repeated `ActionUID`, mode enum, refused on recording rules) per data-model.md `Action attachment.ActionUID`, `Action attachment.Mode`, `Action attachment.RunOnResolve`, `Action attachment.Inputs` and the data-model.md "Rule-level constraints", with the error messages from contracts/rule-attachments.md, in `pkg/services/ngalert/models/alert_rule.go` (tests in `pkg/services/ngalert/models/alert_rule_test.go`)
- [X] T019 Persist `ResponseActions` as JSON in the `response_actions` column on rule and rule version, include it in the rule ↔ version converters and `alertRuleVersion.EqualSpec()`, in `pkg/services/ngalert/store/rules/models.go` and `pkg/services/ngalert/store/rules/compat.go` (round-trip tests in `pkg/services/ngalert/store/rules/compat_test.go`)
- [X] T020 Add `ListRulesReferencingAction(ctx, orgID, actionUID)` using a `filterByContentInResponseActions` LIKE filter followed by an exact JSON check in Go, mirroring the notification-settings lookup, in `pkg/services/ngalert/store/rules/alert_rule.go` (integration test `TestIntegrationListRulesReferencingAction` in `pkg/services/ngalert/store/rules/alert_rule_test.go`)
- [X] T021 Include `ResponseActions` in `ruleWithFolder.Fingerprint()` so attachment edits restart the evaluation routine, in `pkg/services/ngalert/schedule/registry.go` (test in `pkg/services/ngalert/schedule/registry_test.go`) — **Implementation decision**: a fingerprint change resets the rule state (`StateReasonUpdated`), which would end every firing episode and re-run automatic actions on the next tick. Each evaluation already receives the latest rule, so attachment edits take effect without it. `ResponseActions` is therefore explicitly excluded from the fingerprint, with a comment in `registry.go` and a test case in `registry_test.go`.
- [X] T022 Add `AlertRuleResponseAction` and the `response_actions` field on `PostableGrafanaRule`/`GettableGrafanaRule` (contracts/rule-attachments.md "Ruler API") in `pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`; convert both ways in `pkg/services/ngalert/api/compat/compat.go` and `toGettableExtendedRuleNode` in `pkg/services/ngalert/api/api_ruler.go`; validate in `pkg/services/ngalert/api/validation/api_ruler_validation.go`; run `make swagger-gen`

### Store

- [X] T023 Implement the action store (`CreateAction`, `GetAction`, `ListActions` with `type`/`query`/`limit`/`continue`, `UpdateAction` with optimistic lock on `Action.version` that in the same transaction expires the action's `pending_approval` runs with reason `action_changed`, `DeleteAction`) mapping unique-index violations to `nameTaken` and stale versions to `versionConflict`, in `RA/store/actions.go`, per data-model.md `Action.uid`, `Action.name`, `Action.version` and the data-model.md Action "Lifecycle / rules"
- [X] T024 Implement the run store in `RA/store/runs.go`: `InsertRun` (unique on data-model.md `Run.dedupe_key`; returns `ErrRunExists` on conflict), `InsertAutomaticRun` as `INSERT ... SELECT ... WHERE NOT EXISTS` with the lookback guard from research.md R5 over data-model.md `Run.episode_ts`, conditional `TransitionRun(id, from, to, fields)` that succeeds only when exactly one row is affected (data-model.md `Run.version`, `Run.state`), `CountRecentExecutions(orgID, since)` excluding `pending_approval`, `GetRun(orgID, uid, readableFolderUIDs)`, `ListRuns(query)` with the filters from contracts/runs-api.md and a SQL-level `folder_uid IN (...)` visibility filter (data-model.md `Run.folder_uid`), `LatestRunsForRule`, `ListStaleRuns(state, olderThan)` and `DeleteRunsOlderThan(before, batch)` that also deletes the runs' approvals
- [X] T025 [P] Implement `RA/store/approvals.go` (`InsertDecision` returning `ErrAlreadyDecided` on the data-model.md `Approval` unique index, `ListApprovals(runID)`), `RA/store/acknowledgements.go` (`InsertAcknowledgement`, `ListAcknowledgements` with folder filter, `DeleteAcknowledgementsOlderThan`), `RA/store/link_uses.go` (`ClaimLinkUse` on the data-model.md `Response link use` unique index over `Response link use.jti` and `Response link use.operation`, `UpdateLinkUseSilence`, `DeleteLinkUsesOlderThan`), `RA/store/settings.go` (missing row = enabled, per data-model.md `Org settings.response_links_enabled`) and `RA/store/service_accounts.go` (insert-or-reread on PK `org_id`, per data-model.md `Alerting actions service account.service_account_id` and `Alerting actions service account.token_encrypted`)
- [X] T026 Store integration tests in `RA/store/actions_test.go` (`TestIntegrationResponseActionStore`: CRUD, `nameTaken`, `versionConflict`, update expires pending runs) and `RA/store/runs_test.go` (`TestIntegrationResponseActionRunDedupe`: 1000 simulated episodes × 3 goroutine "replicas" inserting concurrently yield exactly 1000 runs (SC-002), skewed `episode_ts` within the lookback window is rejected, conditional transitions, folder visibility filter, rate-limit count, retention batch delete)

### Metrics, service shell, identity, API skeleton

- [X] T027 [P] Register the five metrics from plan.md "Observability" (`grafana_alerting_response_action_runs_total{type,trigger,state}`, `..._run_duration_seconds{type}`, `..._approvals_total{decision}`, `grafana_alerting_response_link_uses_total{operation,result}`, `..._dedupe_conflicts_total`) once through the ngalert metrics registry, following `contribute/backend/instrumentation.md`, in `pkg/services/ngalert/metrics/response_actions.go` and hook it into `pkg/services/ngalert/metrics/ngalert.go`
- [X] T028 Create the `Service` struct and constructor (deps: store, rule store, secrets service, access control, state manager reader, multi-org Alertmanager, settings, feature toggles, metrics, logger `ngalert.response-actions`) with `Enabled(ctx)` that is false when the toggle or data-model.md `Configuration.enabled` is off, in `RA/service.go`
- [X] T029 Implement the per-org *Alerting actions* service account bootstrap: `EnsureServiceAccount(ctx, orgID)` creates `alerting-actions` (basic role `None`, login per data-model.md "Alerting actions service account") via `serviceaccounts.Service`, assigns `fixed:alerting.actions:executor`, records it in the store (loser re-reads on concurrent first use), and `Requester(ctx, orgID)` returns an `identity.Requester` for it, in `RA/identity/service_account.go` (tests in `RA/identity/service_account_test.go`)
- [X] T030 Construct the response actions service inside `AlertNG.init()` in `pkg/services/ngalert/ngalert.go`; add `signingkeys.Service` and `serviceaccounts.Service` parameters to `ngalert.ProvideService`; run `make gen-go`
- [X] T031 Create the Swagger definitions and routes for every endpoint in contracts/actions-api.md and contracts/runs-api.md in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, run `make swagger-gen`, and add a thin `ResponseActionsSrv` in `pkg/services/ngalert/api/api_response_actions.go` registered from `pkg/services/ngalert/api/api.go` whose handlers return `404` when `Service.Enabled` is false and `501` until implemented
- [X] T032 [P] Frontend: create `UA/api/responseActionsApi.ts` injecting endpoints into `alertingApi` (types mirroring contracts/actions-api.md and contracts/runs-api.md; endpoints added per story), and MSW handlers with fixtures in `UA/mocks/server/handlers/responseActions.ts` registered in `UA/mocks/server/all-handlers.ts`

**Checkpoint**: Schema, models, store, attachment field on the ruler API, service shell and skeletons exist. User story work can begin.

---

## Phase 3: User Story 1 - Build an action and run it automatically when an alert fires (Priority: P1) 🎯 MVP

**Goal**: An author creates an HTTP action with a secure header, tests it, attaches it in Automatic mode (via the ruler API), and the action runs exactly once per firing episode across HA replicas, with the run visible on the instance timeline.

**Independent Test**: Create an HTTP action pointing at an `httptest` endpoint, attach it in Automatic mode, fire the rule with three concurrent dispatchers, and check the endpoint receives exactly one request carrying the alert's labels, and that the run (request + response, secret redacted) is returned by the runs API filtered by `instanceFingerprint` and shown on the instance timeline.

### Tests for User Story 1 ⚠️

> Write these tests FIRST and check that they FAIL before implementing

- [X] T033 [P] [US1] Templating unit tests in `RA/templating/render_test.go`: data object fields (research.md R6), label value with `/`, `?`, `#`, `@` cannot change path segments, query or host; host from a label alone refused; host from a `host` input accepted; CRLF in rendered header value refused (`invalid_header_value`); missing reference renders empty and produces a warning
- [X] T034 [P] [US1] Executor unit tests with `httptest.Server` and `testing/synctest` in `RA/executor/http_test.go`: allowed/disallowed destinations and patterns, blocked CIDR via dialer (`blocked_network`), redirect to allowed host keeps non-secure headers and drops secure headers cross-origin, redirect to disallowed host refused, max 5 redirects, timeout recorded with partial response, 4 KiB truncation with marker, accepted status codes, automatic retries 2 extra on 5xx/network error with backoff and `attempts=3`, manual/test never retried
- [X] T035 [P] [US1] Dispatcher unit tests in `RA/dispatcher/dispatcher_test.go`: Normal→Alerting and Pending→Alerting trigger; Recovering→Alerting, NoData, Error, Paused/Updated/RuleDeleted reasons do not; rules without attachments return without allocations (`testing.AllocsPerRun`); one batch insert per evaluation; conflict counted in the dedupe metric; missing action recorded as failed `action_not_found`
- [X] T036 [P] [US1] API integration tests `TestIntegrationResponseActionsAPI` in `pkg/tests/api/alerting/api_response_actions_test.go`: create/get/list/update with secure header masked as `"secure": true` and no `value` (FR-005), `secureValuesMustBeReentered` on URL or destinations change (FR-006), `nameTaken`, `versionConflict`, 403 for Viewer write, Test with sample and existing instance (folder read required), runs list hides runs of unreadable folders and returns 404 for their detail (SC-010), endpoints 404 with the toggle off
- [X] T037 [P] [US1] End-to-end HA test `TestIntegrationResponseActionAutomaticRunHA` in `RA/dispatcher/dispatcher_integration_test.go`: three dispatchers sharing one DB process the same transitions for 50 evaluations; endpoint receives exactly one request per episode; resolve + re-fire produces one more (US1-AS3/4/5)

### Implementation for User Story 1 (backend)

- [X] T038 [US1] Implement the template renderer in `RA/templating/render.go`: build the data object `{Labels, Annotations, Values, RuleUID, RuleTitle, Inputs, ExternalURL, Fingerprint, StartsAt}` from a state-cache entry or a sample instance, render with `grafana/alerting/templates` (`GrafanaKind`), placeholder-token URL rendering with per-component escaping, host-origin check (literal text or data-model.md `Input.type` `host` only), CRLF refusal for header values, and unresolved-reference warnings
- [X] T039 [P] [US1] Implement destination matching for data-model.md `HTTPSettings.allowedDestinations` (default port by scheme, exact IP literals, `*.` suffix) in `RA/executor/destinations.go`, and a `net.Dialer.Control` guard rejecting resolved IPs inside data-model.md `Configuration.blocked_networks` in `RA/executor/dialer.go`
- [X] T040 [US1] Implement the HTTP executor in `RA/executor/http.go`: client from `alertinghttp.TransportConfig` with proxy and TLS defaults and `User-Agent: Grafana/<version> AlertingResponseActions`; `CheckRedirect` re-checking destinations and dropping secure headers on cross-origin hops; per-request timeout from data-model.md `HTTPSettings.timeoutSeconds`; success per data-model.md `HTTPSettings.acceptedStatusCodes`; response read via 4 KiB `io.LimitReader` then drain to 64 KiB; retries for automatic runs only (2 s, 8 s + jitter); decrypt secure headers only here; return a result built with `models.NewRecordedRequest` and `RedactResponseHeaders`
- [X] T041 [US1] Implement action library operations in `RA/actions.go`: create/update/get/list with secure header values encrypted via `secrets.Service.Encrypt(..., secrets.WithoutScope())` into data-model.md `Action.secure_settings` and masked on every read; on update, keep secure values sent without `value`, and enforce re-entry when `HTTPSettings.url` or `HTTPSettings.allowedDestinations` change (FR-006); `alert.actions:read`/`write` checks; `attachedRules` and `attachedRulesHiddenCount` from `ListRulesReferencingAction` filtered by caller's folder read access
- [X] T042 [US1] Implement the run lifecycle in `RA/runs.go`: snapshot data-model.md `Run.action_name`, `Run.action_version`, `Run.rule_title`, `Run.instance_fingerprint` and `Run.instance_labels` at creation; `executeRun` (per-org cap check against data-model.md `Configuration.max_executions_per_minute` → failed `rate_limited` and not sent; transition `running` → `succeeded`/`failed` with response fields, `attempts`, `duration_ms`, `error`); increment `runs_total` and `run_duration_seconds`; one Info log line per finished run with `org_id`, `rule_uid`, `action_uid`, `run_uid`, `trigger`, `state`, `duration_ms` and no headers or bodies (FR-052); `GetRun`/`ListRuns` resolving the caller's readable folder UIDs for the SQL visibility filter (FR-046)
- [X] T043 [US1] Implement Test in `RA/test.go`: sample or existing instance (existing requires rule folder read), optional unsaved `spec` (stored secure values usable only if URL and destinations unchanged), executes through the same executor path with trigger `test`, never retried, counts toward the rate limit, returns `run`, `sent` and `warnings` (contracts/actions-api.md "POST .../test")
- [X] T044 [US1] Implement the dispatcher in `RA/dispatcher/dispatcher.go`: rule-attachment index kept current from the scheduler registry; `OnTransitions(ctx, rule, transitions)` with the firing trigger conditions from research.md R5; builds automatic runs with `episode_ts` from `FiredAt`; one `InsertAutomaticRun` batch per evaluation; hands won inserts to a bounded worker pool sized by data-model.md `Configuration.executor_workers`; records `action_not_found` when the action is gone
- [X] T045 [US1] Pass the transitions returned by `ProcessEvalResults` to `dispatcher.OnTransitions` in `(*alertRule).evaluate` in `pkg/services/ngalert/schedule/alert_rule.go`, wiring the dispatcher into the scheduler from `pkg/services/ngalert/ngalert.go` (nil-safe when the feature is disabled)
- [X] T046 [US1] Add a background sweeper started from `RA/service.go` in `RA/sweeper.go` that every minute moves `running` runs older than `timeout × attempts + 60s` to `failed` with reason `interrupted` via conditional updates (contracts/runs-api.md "Expiry"); test with `testing/synctest` in `RA/sweeper_test.go`
- [X] T047 [US1] Implement handlers for `GET/POST /api/v1/alerting/response-actions`, `GET/PUT /api/v1/alerting/response-actions/{uid}`, `POST .../{uid}/test`, `GET .../runs` and `GET .../runs/{uid}` in `pkg/services/ngalert/api/api_response_actions.go` (parse, call service, map errors only)
- [X] T048 [US1] Enforce in the ruler save path that attaching requires `alert.actions:read` and that every attachment's action exists with required, known and type-convertible inputs (data-model.md `Action attachment.ActionUID`, `Action attachment.Inputs`), returning the contracts/rule-attachments.md messages, in `RA/attachments.go` called from `pkg/services/ngalert/api/api_ruler.go` (tests in `pkg/services/ngalert/api/api_ruler_test.go`)
- [X] T049 [P] [US1] Register usage statistics `stats.alerting.response_actions.actions.{http,grafana}.count` and `stats.alerting.response_actions.attachments.{automatic,manual}.count` via `usagestats.Service.RegisterMetricsFunc` in `RA/usagestats.go`
- [X] T050 [P] [US1] Add the **Alerting → Response actions** nav entry (gated by the toggle and `alert.actions:read`) in `pkg/services/navtree/navtreeimpl/navtree.go`

### Implementation for User Story 1 (frontend)

- [X] T051 [P] [US1] Add `listActions`, `getAction`, `createAction`, `updateAction`, `testAction`, `listRuns` and `getRun` endpoints with cache tags in `UA/api/responseActionsApi.ts` and matching MSW handlers in `UA/mocks/server/handlers/responseActions.ts`
- [X] T052 [P] [US1] Create `UA/components/response-actions/library/ActionsListPage.tsx` (list, search, type filter, empty state, **New action**; gated by `useFlagAlertingResponseActions` and `AlertingActionsRead`)
- [X] T053 [US1] Create the HTTP action editor in `UA/components/response-actions/library/ActionEditorPage.tsx` and `UA/components/response-actions/library/HttpActionFields.tsx` with `react-hook-form`: name, description, inputs editor, method, URL template, headers with **secure** toggle (stored secure values show "configured", re-entry required after URL/destination change), body template, accepted codes, timeout, allowed destinations; client-side validation mirroring data-model.md `Action.name`, `Input.name`, `HTTPSettings.timeoutSeconds`, `HTTPSettings.allowedDestinations` and `HTTPSettings.acceptedStatusCodes`; server `messageId` errors mapped to fields
- [X] T054 [US1] Create `UA/components/response-actions/library/TestActionDrawer.tsx`: sample-instance editor (labels, annotations, values) or instance picker limited to readable rules, inputs, shows rendered request, response status, headers and body as plain text in `<pre>` (FR-053), and template warnings
- [X] T055 [US1] Register routes `/alerting/response-actions`, `/alerting/response-actions/new` and `/alerting/response-actions/:uid/edit` in `public/app/features/alerting/routes.tsx`
- [X] T056 [US1] Add a `'response-action'` entry type and an `'actions'` filter to the instance timeline, fed by `listRuns({instanceFingerprint})`, rendering state, status and error as plain text, in `UA/triage/instance-details/InstanceTimeline.tsx` and `UA/triage/instance-details/timelineUtils.ts`
- [X] T057 [P] [US1] Frontend tests (RTL + MSW, `frontend-testing-strategy` skill): `UA/components/response-actions/library/ActionEditorPage.test.tsx` (create with secure header, re-entry prompt, server validation errors), `UA/components/response-actions/library/TestActionDrawer.test.tsx` (response shown as text, warnings), `UA/triage/instance-details/InstanceTimeline.test.tsx` (run entries and filter)

**Checkpoint**: US1 is fully functional and testable on its own (attachments made through the ruler API).

---

## Phase 4: User Story 2 - Silence and acknowledge from chat without logging in (Priority: P1)

**Goal**: Notifications for rules with attachments carry signed **Acknowledge**/**Silence** buttons (and `responseLinks` in webhooks); an anonymous visitor confirms on a Grafana page and the silence or acknowledgement is created exactly once. Template authors can add custom links with `responseLink`.

**Independent Test**: Fire a rule with an attachment to a webhook contact point; take `alerts[0].responseLinks.silence_4h`; `GET` the page with no session (nothing created); `POST` inspect then confirm with a display name; check one 4h silence on the instance labels created by *Alerting actions* with the unverified name in the comment; confirm again (same silence, `alreadyExisted: true`); tamper the token (refused); turn the org setting off (refused, no new links).

### Upstream `grafana/alerting` (external module, separate PR first)

- [ ] T058 [US2] In `github.com/grafana/alerting` `templates/template_data.go` and `templates/factory.go`: add the `ResponseLinkProvider` interface (`Links(alert) map[string]string`, `Link(alert, op string, params []string) (string, error)`), `templates.Config.ResponseLinks`, `ExtendedAlert.ResponseLinks` (json `responseLinks,omitempty`) filled in `ExtendData`, and the `responseLink` template func returning `""` when no provider is set (research.md R9); unit tests alongside
- [ ] T059 [US2] In `github.com/grafana/alerting` `notify/grafana_alertmanager.go`, `receivers/slack/v1/slack.go`, `receivers/teams/v1/teams.go` and `receivers/webhook/webhook.go`: add `GrafanaAlertmanagerOpts.ResponseLinks`, Slack link-button `actions` blocks (no `action_id`), Teams `Action.OpenUrl` items, webhook `responseLinks` per alert, at most 5 alerts with buttons per message (contracts/response-links.md "Default buttons"); tests per receiver
- [ ] T060 [US2] After the upstream PR merges, bump `github.com/grafana/alerting` in `go.mod`/`go.sum` (and `make update-workspace` if needed) and fix compile errors

### Tests for User Story 2 ⚠️

- [X] T061 [P] [US2] Link forgery suite (SC-006) in `RA/links/token_test.go`: every claim mutated, payload byte changed, `alg=none`, wrong `kid` prefix, unknown `kid`, expired, `iat` beyond 60 s skew, unknown `op`, unknown `p` key, unknown org; all refused; a valid token round-trips
- [X] T062 [P] [US2] Provider and template func tests in `RA/links/provider_test.go`: no links for rules without attachments, org setting off, toggle off; default keys and one `run_<actionUID>` per Manual attachment; default silence durations above data-model.md `Configuration.max_link_silence_duration` omitted; `responseLink` errors on unknown key, invalid duration, `scope=labels` without matchers; preview mode issues `exp = iat`
- [X] T063 [P] [US2] Confirm-flow tests in `RA/links/confirm_test.go` (with `testing/synctest` for rate-limit windows): inspect never mutates; silence scopes `instance`/`rule`/`labels`; duration clamped not extended; second confirm returns existing active silence; expired silence → new silence and link-use row updated; acknowledge works after the instance resolved; `run`/`approve` return `401` with `redirectTo`; per-IP and per-`jti` limits return `429`; org setting off → `403 disabled`; deleted rule → `404 ruleNotFound`
- [X] T064 [P] [US2] API integration test `TestIntegrationResponseLinks` in `pkg/tests/api/alerting/api_response_links_test.go`: `GET` on the API paths is not registered, anonymous inspect/confirm end to end, silence `createdBy` is the service account, comment marks the display name unverified, `Cache-Control: no-store`, settings `PUT` requires org admin

### Implementation for User Story 2 (backend)

- [X] T065 [US2] Implement JWS ES256 signing and verification in `RA/links/token.go` using `signingkeys.Service.GetOrCreatePrivateKey(ctx, "alerting-response-links", jose.ES256)` and `GetJWKS` filtered by the `alerting-response-links-` `kid` prefix, with the claims and verification rules of contracts/response-links.md "Token", `exp = iat + ` data-model.md `Configuration.link_validity`, `jti` of 16 random bytes, URL `<root_url>/alerting/respond?t=<token>`
- [X] T066 [US2] Implement the links provider in `RA/links/provider.go` (`Links` for default buttons, `Link` for the template func with `printf`-built matcher parsing, preview mode) reading org, rule UID and fingerprint from the alert, using the dispatcher's rule-attachment index and `OrgSettings`
- [X] T067 [P] [US2] Implement per-replica token-bucket limiters (per source IP at data-model.md `Configuration.link_rate_limit_per_minute`, per `jti` at 5/min) with `golang.org/x/time/rate` and bounded LRU eviction in `RA/links/ratelimit.go`
- [X] T068 [US2] Implement `Inspect` and `Confirm` in `RA/links/confirm.go` as a closed `switch` on `op`: acknowledge inserts an acknowledgement (actor `link`, or `user` with a valid session) per data-model.md `Acknowledgement.actor_type` and `Acknowledgement.display_name`; silence claims the link use, builds matchers by scope, clamps duration, creates the silence through the multi-org Alertmanager as the `RA/identity` requester with `createdBy` and comment from contracts/response-links.md, stores data-model.md `Response link use.silence_id`, writes a `kind=silence` audit row; `run`/`approve` return the login redirect; increments `link_uses_total{operation,result}`
- [X] T069 [US2] Implement `NoAuth` `POST /api/alerting/response-links/inspect` and `POST /api/alerting/response-links/confirm` (JSON body, `Cache-Control: no-store`, source IP honouring trusted proxies) in `pkg/services/ngalert/api/api_response_links.go`, registered from `pkg/services/ngalert/api/api.go`
- [X] T070 [P] [US2] Register `GET /alerting/respond` with `reqNoAuth` → `hs.Index` in `pkg/api/api.go`
- [X] T071 [US2] Implement `GET/PUT /api/v1/alerting/response-actions/settings` (PUT requires `alert.actions.settings:write`) and `GET /api/v1/alerting/response-actions/acknowledgements` with the folder visibility rule, in `RA/settings.go`, `RA/acknowledgements.go` and handlers in `pkg/services/ngalert/api/api_response_actions.go`
- [ ] T072 [US2] Pass the links provider into `GrafanaAlertmanagerOpts.ResponseLinks` in `pkg/services/ngalert/notifier/alertmanager.go`, and the preview-mode provider into template testing in `pkg/services/ngalert/notifier/templates.go`; no provider in remote-Alertmanager modes
- [ ] T073 [P] [US2] Add Acknowledge and Silence 1h/4h/24h link buttons (from `ResponseLinks`) next to the existing Silence button in `emails/templates/partials/alerting/instance_details.mjml`, then rebuild `public/emails/*.html`

### Implementation for User Story 2 (frontend)

- [X] T074 [P] [US2] Add `inspectResponseLink`, `confirmResponseLink`, `getResponseSettings`, `updateResponseSettings` and `listAcknowledgements` endpoints in `UA/api/responseActionsApi.ts` and MSW handlers in `UA/mocks/server/handlers/responseActions.ts`
- [X] T075 [US2] Create the anonymous, mobile-friendly `UA/components/response-actions/respond/ResponseLinkConfirmPage.tsx`: reads `t`, calls inspect on load (no mutation), shows operation, rule title, matchers, duration (and clamped value), optional "Your name (unverified)" field (≤100 chars), **Confirm** button, result view, `alreadyExisted` view, `401` redirect to login with `redirectTo`, and friendly error pages per messageId explaining how to respond from Grafana
- [X] T076 [US2] Register the `/alerting/respond` route with `allowAnonymous: true` and `chromeless: true` (public-dashboard pattern) in `public/app/features/alerting/routes.tsx`
- [X] T077 [P] [US2] Create `UA/components/response-actions/settings/ResponseButtonsSetting.tsx` (org admin toggle for response buttons) and mount it on the Response actions library page header/settings area in `UA/components/response-actions/library/ActionsListPage.tsx`
- [X] T078 [P] [US2] Add `responseLink` with signature and documentation to the template editor in `UA/components/receivers/editor/language.ts` and `UA/components/receivers/editor/alertManagerSuggestions.ts`
- [X] T079 [US2] Add acknowledgement entries (unverified names labelled "unverified") to the timeline in `UA/triage/instance-details/InstanceTimeline.tsx` and `UA/triage/instance-details/timelineUtils.ts`
- [X] T080 [P] [US2] Frontend tests in `UA/components/response-actions/respond/ResponseLinkConfirmPage.test.tsx` (load does not call confirm, confirm flow, already-existed, each error page, run link redirects to login) and `UA/components/response-actions/settings/ResponseButtonsSetting.test.tsx`

**Checkpoint**: US2 works on its own (with any attachment on the rule) and with US1.

---

## Phase 5: User Story 3 - Run a manual action from the alert, with approval for risky changes (Priority: P2)

**Goal**: Users who can act on instances run Manual attachments from Grafana or a notification **Run** button; approval-required actions wait for a quorum of distinct eligible approvers and execute exactly once.

**Independent Test**: Approval-required action (quorum 2) attached in Manual mode; user A runs (pending); A approve → `403 requesterCannotApprove`; B approve → 1 of 2; B again → `alreadyDecided: true`, "Already approved by you"; C approve → executes once and C receives the finished run; the run lists requester, both approvals and the response.

### Tests for User Story 3 ⚠️

- [X] T081 [P] [US3] Approval integration tests `TestIntegrationResponseActionApprovals` in `RA/approvals/approvals_test.go` (SC-004): requester refused; double approve is idempotent; quorum 1/2/3; concurrent final approvals from goroutines execute exactly once; reject moves to `rejected` and never sends; approver who lost `alert.actions:approve` or folder read no longer counts; action edit before quorum expires the run with `action_changed`
- [X] T082 [P] [US3] Expiry test with `testing/synctest` in `RA/sweeper_test.go`: `pending_approval` older than 2 h → `expired` with `approval_timeout`, not approvable afterwards
- [X] T083 [P] [US3] API integration tests in `pkg/tests/api/alerting/api_response_actions_test.go`: manual run allowed with `alert.instances:create` or folder-scoped `alert.silences:create`, refused for Viewer (FR-014); `404 instanceNotFound`; `429` returns a recorded `rate_limited` run; approval-policy edits without `alert.actions:approve` return `403 approvalPermissionRequired` (FR-023); Test of an approval-required action returns `sent: false` and `not_sent_requires_approval`

### Implementation for User Story 3 (backend)

- [X] T084 [US3] Implement `CreateManualRun` in `RA/runs.go` following contracts/runs-api.md "POST .../runs" checks in order (rule and attachment exist, instance-act permission, instance in state cache), trigger `manual`, requester user, synchronous execution within the timeout, or `pending_approval` with data-model.md `Run.quorum` copied from data-model.md `Action.approval_quorum` when approval is required
- [X] T085 [US3] Route every run of an approval-required action (automatic, manual, link) to `pending_approval` instead of executing, in `RA/runs.go` and `RA/dispatcher/dispatcher.go`; make Test render but not send for those actions (`not_sent_requires_approval`, FR-008) in `RA/test.go`
- [X] T086 [US3] Enforce FR-023 in `RA/actions.go`: if the stored data-model.md `Action.approval_required` is true, any update or delete needs `alert.actions:approve` (`approvalPermissionRequired`); false→true needs only write
- [X] T087 [US3] Implement `Decide(ctx, user, runUID, decision, source)` in `RA/approvals/approvals.go` with the single-transaction flow of contracts/runs-api.md "Approval semantics": visibility (`404`), eligibility (`notApprover`, `requesterCannotApprove`), `InsertDecision` (already decided → `200 alreadyDecided`), non-pending → current run with final-state message, reject via conditional update, approve recount re-evaluating each stored approver with `accesscontrol.Service` (FR-024), conditional `pending_approval → running` guarded by `action_version`, then synchronous execution after commit; data-model.md `Approval.decision` and `Approval.source`; increments `approvals_total{decision}`
- [X] T088 [US3] Extend the sweeper in `RA/sweeper.go` to expire `pending_approval` runs older than 2 h with reason `approval_timeout` (FR-027)
- [X] T089 [US3] Implement pending-approval notifications in `RA/approvals/notify.go`: post a synthetic alert to the org's Alertmanager with labels `__alert_rule_uid__`, `alertname="Response action pending approval: <action>"`, `__response_action_run__`, annotation `__responseActionApproval__`, `EndsAt` = run expiry, resolved when the run leaves `pending_approval`; extend `RA/links/provider.go` to render **Approve**/**Reject** links (`op=approve`) for these alerts (research.md R11)
- [X] T090 [US3] Implement handlers `POST /api/v1/alerting/response-actions/runs`, `POST .../runs/{uid}/approve` and `POST .../runs/{uid}/reject` in `pkg/services/ngalert/api/api_response_actions.go`

### Implementation for User Story 3 (frontend)

- [X] T091 [P] [US3] Add `createManualRun`, `approveRun` and `rejectRun` endpoints in `UA/api/responseActionsApi.ts` and MSW handlers in `UA/mocks/server/handlers/responseActions.ts`
- [X] T092 [US3] Create `UA/components/response-actions/RunActionMenu.tsx` (lists attached actions for an instance, confirm dialog, disabled with tooltip when the user lacks instance-act permission, shows pending/finished result) and add it as a column/menu in `UA/components/rules/AlertInstancesTable.tsx`
- [X] T093 [US3] Create the manual-run landing page for notification **Run** buttons (`/alerting/response-actions/run?rule=&action=&fp=`) in `UA/components/response-actions/runs/ManualRunPage.tsx` and register its route in `public/app/features/alerting/routes.tsx`
- [X] T094 [US3] Create `UA/components/response-actions/runs/ApprovalPanel.tsx` (approvals count `N of quorum`, approver list with source, **Approve**/**Reject**, "Already approved by you" messages, passes `?source=` from the URL) and mount it in `UA/components/response-actions/runs/RunDetailsPage.tsx`
- [X] T095 [P] [US3] Add the approval fields (**Requires approval**, quorum 1–3 per data-model.md `Action.approval_quorum`, disabled without `AlertingActionsApprove` when the stored action requires approval) to `UA/components/response-actions/library/ActionEditorPage.tsx`
- [X] T096 [P] [US3] Frontend tests in `UA/components/response-actions/RunActionMenu.test.tsx` (Viewer cannot run, Editor can) and `UA/components/response-actions/runs/ApprovalPanel.test.tsx` (approve, already approved, reject, requester sees no approve)

**Checkpoint**: US3 works with US1; its frontend approval panel needs the US4 run detail page.

---

## Phase 6: User Story 4 - See and debug exactly what ran (Priority: P2)

**Goal**: Runs are listed (global, per rule) and inspectable with full request/response (redacted), **Copy as curl**, latest status per attached action, and retention cleanup.

**Independent Test**: Run an action that returns `400`; open it from the timeline, the rule's **Runs** tab and **Alerting → Response actions → Runs**; all FR-043 fields are shown with `Authorization: [REDACTED]`; Copy as curl output (after replacing the placeholder) reproduces the request; runs older than retention are deleted; a user without folder access sees none of the rule's runs.

### Tests for User Story 4 ⚠️

- [X] T097 [P] [US4] Curl builder tests in `UA/components/response-actions/runs/curl.test.ts`: single quotes escaped as `'\''`, newlines and `$` in bodies, redacted headers become `'<REDACTED:Name>'`, method and URL preserved
- [X] T098 [P] [US4] Retention test `TestIntegrationResponseActionRetention` in `RA/store/runs_test.go`: runs, approvals, acknowledgements and link uses older than data-model.md `Configuration.run_retention` are deleted in batches of 1000; newer ones kept
- [X] T099 [P] [US4] Frontend tests in `UA/components/response-actions/runs/RunsListPage.test.tsx` (filters by rule, action, state) and `UA/components/response-actions/runs/RunDetailsPage.test.tsx` (all fields, body rendered as text not markup, truncated marker)

### Implementation for User Story 4 (backend)

- [X] T100 [US4] Implement `GET /api/v1/alerting/response-actions/rules/{ruleUID}/latest-runs` (one entry per attachment, rule read required) in `RA/runs.go` and the handler in `pkg/services/ngalert/api/api_response_actions.go`
- [X] T101 [US4] Add the retention job calling `DeleteRunsOlderThan(now - run_retention)` plus acknowledgement and link-use cleanup in batches of 1000 in `pkg/services/cleanup/cleanup.go`, retention from data-model.md `Configuration.run_retention`

### Implementation for User Story 4 (frontend)

- [X] T102 [P] [US4] Add the `getLatestRuns` endpoint in `UA/api/responseActionsApi.ts` and an MSW handler in `UA/mocks/server/handlers/responseActions.ts`
- [X] T103 [P] [US4] Implement `buildCurlCommand(run)` in `UA/components/response-actions/runs/curl.ts` (research.md R12)
- [X] T104 [P] [US4] Create `UA/components/response-actions/runs/RunStateBadge.tsx` (all states including "Approved" from `approvedAt`)
- [X] T105 [US4] Create `UA/components/response-actions/runs/RunsListPage.tsx` with rule/action/state filters, pagination via `continue`, and links to detail
- [X] T106 [US4] Create `UA/components/response-actions/runs/RunDetailsPage.tsx`: action, rule, instance labels, trigger, requester (unverified link names labelled), approvals, method, final URL, redirects, headers, body, response status/headers/body in `<pre>` text nodes with truncated marker, attempts, duration, reason, error, and **Copy as curl**
- [X] T107 [US4] Register `/alerting/response-actions/runs` and `/alerting/response-actions/runs/:uid` in `public/app/features/alerting/routes.tsx`, and link timeline entries to the run detail page in `UA/triage/instance-details/InstanceTimeline.tsx`
- [X] T108 [US4] Add a **Runs** tab (runs filtered by `ruleUID`) and the latest run status per attached action (FR-049) to the rule detail page in `UA/components/rule-viewer/activeTab.ts`, `UA/components/rule-viewer/RuleViewer.tsx` and a new `UA/components/rule-viewer/tabs/ResponseActionRuns.tsx`

**Checkpoint**: US4 works with US1's runs.

---

## Phase 7: User Story 5 - Perform operations in Grafana itself (Priority: P3)

**Goal**: Grafana actions (*Create silence*, *Add annotation*, *Pause rule*, *Grafana API request*) run as the per-org *Alerting actions* service account with minimal permissions; `api_request` needs org admin to write.

**Independent Test**: Create an *Add annotation* action, attach it in Automatic mode, fire the rule; the annotation exists, created by the service account; delete the author user, fire again, still works. An Editor creating an `api_request` action gets `403`; an `api_request` to an endpoint the service account lacks permission for fails with `unauthorized`.

### Tests for User Story 5 ⚠️

- [X] T109 [P] [US5] Grafana operation tests in `RA/executor/grafana_test.go`: each built-in operation performed as the service account requester; insufficient permission recorded as `unauthorized` and not performed; `pauseRule` empty `ruleUID` pauses the triggering rule
- [X] T110 [P] [US5] API integration tests in `pkg/tests/api/alerting/api_response_actions_test.go`: Editor create/update of `api_request` → `403` (FR-041), built-ins allowed for Editors; first Grafana run creates the service account with basic role `None` and the executor role (US5-AS1); `api_request` loopback returns `403` → run failed `unauthorized` (US5-AS3); action keeps working after the author is deleted

### Implementation for User Story 5

- [X] T111 [US5] Implement the built-in Grafana operations in `RA/executor/grafana.go`: *Create silence* (multi-org Alertmanager `CreateSilence`, matchers by scope with templated values, per data-model.md `GrafanaSettings.silence`), *Add annotation* (`annotations.Repository.Save`, per data-model.md `GrafanaSettings.annotation`), *Pause rule* (rule store update `IsPaused=true`, per data-model.md `GrafanaSettings.pauseRule`), all using `identity.Requester` from `RA/identity`, recording `{operation, target}` via `NewRecordedRequest`
- [X] T112 [US5] Implement the service-account loopback token (create once per org, encrypt into data-model.md `Alerting actions service account.token_encrypted`, rotate when the account is recreated) in `RA/identity/token.go`, and the `api_request` loopback executor (address from `cfg.Protocol`, `cfg.HTTPPort`, `127.0.0.1` or non-wildcard `cfg.HTTPAddr`, `cfg.AppSubURL`; TLS verify skipped only for loopback; `403` → `unauthorized`; startup reachability check) per data-model.md `GrafanaSettings.apiRequest`, in `RA/executor/grafana_api_request.go`
- [X] T113 [US5] Require the org admin role for create/update of actions whose data-model.md `GrafanaSettings.operation` is `api_request` (FR-041), and dispatch execution by `Action.type` to the Grafana executor, in `RA/actions.go` and `RA/runs.go`
- [X] T114 [P] [US5] Frontend: create `UA/components/response-actions/library/GrafanaActionFields.tsx` (operation picker, silence/annotation/pause-rule/API-request sub-forms; API request option hidden or disabled for non-admins) and wire the action type switch into `UA/components/response-actions/library/ActionEditorPage.tsx`
- [X] T115 [P] [US5] Frontend test `UA/components/response-actions/library/GrafanaActionFields.test.tsx` (each operation's fields, API request unavailable to Editors)

**Checkpoint**: US5 works with US1's library and executor.

---

## Phase 8: User Story 6 - Attach actions to rules and manage them as code (Priority: P3)

**Goal**: Attachments are editable in the rule editor and round-trip through provisioning API, export (YAML/JSON/HCL), file provisioning, the k8s `AlertRule` resource and cloud migration; on-resolve runs work; attached actions cannot be deleted.

**Independent Test**: Attach an action in the rule editor; export YAML and HCL and see `responseActions` with inputs and no secrets; change an input through file provisioning and see it in the UI; resolve an instance with **also run on resolve** and see exactly one resolve run; delete the action → `409 actionInUse` listing the rule.

### Tests for User Story 6 ⚠️

- [X] T116 [P] [US6] Round-trip tests: provisioning API and export in `pkg/services/ngalert/api/api_provisioning_test.go` (YAML/JSON/HCL, no secret values in output); HCL in `pkg/services/ngalert/api/hcl/hcl_test.go`; file provisioning in `pkg/services/provisioning/alerting/rules_types_test.go`; k8s conversion in `pkg/registry/apps/alerting/rules/alertrule/compat_test.go` (and `TestListItemLayoutsMatch` still passes)
- [X] T117 [P] [US6] Dispatcher resolve tests in `RA/dispatcher/dispatcher_test.go`: Alerting→Normal and Recovering→Normal trigger once per resolve for automatic attachments with `RunOnResolve`; manual attachments do not auto-run; Paused/Updated/RuleDeleted resets never trigger
- [X] T118 [P] [US6] Delete-refusal API test in `pkg/tests/api/alerting/api_response_actions_test.go`: `409 actionInUse` with `attachedRules`, unreadable rules only counted

### Implementation for User Story 6 (backend)

- [X] T119 [US6] Add `responseActions` (camelCase per contracts/rule-attachments.md) to `ProvisionedAlertRule` and `AlertRuleExport` in `pkg/services/ngalert/api/tooling/definitions/provisioning_alert_rules.go`, convert in `pkg/services/ngalert/api/compat/compat.go`, apply the same referential validation (`RA/attachments.go`) in `pkg/services/ngalert/provisioning/alert_rules.go`; run `make swagger-gen`
- [X] T120 [US6] Emit a `response_action { action_uid, mode, run_on_resolve, inputs }` block per attachment in the HCL export in `pkg/services/ngalert/api/api_provisioning.go` and `pkg/services/ngalert/api/hcl/hcl.go`
- [X] T121 [P] [US6] Add `responseActions` to `AlertRuleV1` and its mapping in `pkg/services/provisioning/alerting/rules_types.go`, failing the provisioning run on validation errors
- [X] T122 [P] [US6] Add `#ResponseAction` and `responseActions?` identically to `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, run `make gen-apps`, and convert both directions in `pkg/registry/apps/alerting/rules/alertrule/compat.go`
- [X] T123 [P] [US6] Carry `ResponseActions` in the cloud-migration snapshot in `pkg/services/cloudmigration/cloudmigrationimpl/snapshot_mgmt_alerts.go`
- [X] T124 [US6] Add resolve dispatch per data-model.md `Action attachment.RunOnResolve` (trigger conditions from research.md R5, `episode_ts` from `ResolvedAt`, transition `resolved`) in `RA/dispatcher/dispatcher.go`
- [X] T125 [US6] Implement `DELETE /api/v1/alerting/response-actions/{uid}` refusing with `409 actionInUse` and `attachedRules` while any rule references the action (FR-009) in `RA/actions.go` and `pkg/services/ngalert/api/api_response_actions.go`

### Implementation for User Story 6 (frontend)

- [X] T126 [P] [US6] Add `responseActions` to the rule form values and defaults, and convert form ↔ DTO (ruler and app-platform paths) in `UA/types/rule-form.ts`, `UA/rule-editor/formDefaults.ts`, `UA/utils/rule-form.ts` and `UA/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts`
- [X] T127 [US6] Create `UA/components/rule-editor/response-actions/ResponseActionsStep.tsx` (pick action from the library, fill inputs with required/type validation per data-model.md `Action attachment.Inputs`, **Automatic**/**Manual**, **also run on resolve** defaulting off, max 10, no duplicates; hidden for recording rules and when the toggle is off) and add the step to `UA/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`
- [X] T128 [P] [US6] Add a **Delete** action with the `actionInUse` error listing attached rules in `UA/components/response-actions/library/ActionsListPage.tsx` and the `deleteAction` endpoint in `UA/api/responseActionsApi.ts`
- [X] T129 [P] [US6] Frontend tests `UA/components/rule-editor/response-actions/ResponseActionsStep.test.tsx` (required inputs block save, mode and on-resolve saved, round-trip to DTO) and `UA/utils/rule-form.test.ts` (form ↔ DTO)

**Checkpoint**: All six user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story security suites, E2E, docs, generation and lint

- [X] T130 Planted-secret suite (SC-005) `TestIntegrationResponseActionsPlantedSecret` in `pkg/tests/api/alerting/api_response_actions_secrets_test.go`: create an action with a known secret, run it, then assert the secret appears in no list/get/export/provisioning/k8s rule response, run record, or captured log output
- [X] T131 [P] Add usage statistic `stats.alerting.response_actions.runs.link_share` (7-day percentage) in `RA/usagestats.go`
- [X] T132 [P] Playwright E2E spec covering create, test, attach and view run in `e2e-playwright/alerting-suite/response-actions.spec.ts`
- [X] T133 [P] Documentation (follow `docs/AGENTS.md`): new page `docs/sources/alerting/configure-notifications/response-actions.md` covering the library, attachments, approvals, response buttons, `responseLink` (`printf` form), allowed destinations, `blocked_networks`, the HA recommendation `ha_single_node_evaluation`, the remote-Alertmanager limitation, and the warning that response bodies are visible to rule readers
- [X] T134 [P] Run `make i18n-extract` for all new frontend strings (`public/locales/en-US/grafana.json`)
- [X] T135 Toggle-off verification test in `pkg/tests/api/alerting/api_response_actions_test.go`: endpoints `404`, no `responseLinks`, no automatic runs, rule export still round-trips `responseActions`
- [X] T136 Run `make gen-go`, `make swagger-gen`, `make gen-apps`, `make lint-go`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write`, and fix findings across changed files
- [X] T137 Walk through every scenario in `specs/001-alert-response-actions/quickstart.md` and record any deviation as a follow-up task in this file

### Follow-ups recorded by T137

- [ ] T138 [US2] Follow-up, blocked on the upstream `grafana/alerting` release (T058–T060): pass `responseactions.Service.Links().Provider(orgID, false)` into `GrafanaAlertmanagerOpts.ResponseLinks` and the preview provider into template testing (T072); quickstart scenario 3 steps 1, 5 (no `responseLinks` in new notifications) and 6 fail until then
- [ ] T139 [US2] Follow-up, blocked on T138: add the Acknowledge and Silence 1h/4h/24h buttons to `emails/templates/partials/alerting/instance_details.mjml` and rebuild `public/emails/*.html` (T073)
- [ ] T141 Follow-up: runs store the state cache ID as `instance_fingerprint`, while response links and acknowledgements use `links.Fingerprint(labels)`; unify on one fingerprint so acknowledgements and runs of the same instance can be joined (manual-run lookup already accepts both)
- [ ] T140 Follow-up: run `pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts` and walk quickstart scenarios 1–8 in a browser against `make run`; this session verified them through the API integration tests and unit tests only

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all user stories
- **User stories (Phases 3–8)**: depend on Foundational; can then proceed in parallel or in priority order (US1 → US2 → US3 → US4 → US5 → US6)
- **Polish (Phase 9)**: depends on the stories it covers (T130 and T135 need US1, US2 and US6; T132 needs US1, US4 and US6 frontend)

### User Story Dependencies

- **US1 (P1)**: Foundational only. Delivers library, executor, dispatcher and runs API used by US3–US5.
- **US2 (P1)**: Foundational only for the confirm/inspect flow and the confirmation page. Buttons in notifications need the upstream module (T058–T060) first. The `run_<action>` buttons lead to US3's manual-run page; without US3 the login redirect lands on a page that does not exist yet, so ship T093 before enabling Run buttons, or hide them until US3 is done.
- **US3 (P2)**: needs US1 (executor and runs). Its frontend `ApprovalPanel` mounts in US4's `RunDetailsPage` (T106). Pending-approval Approve/Reject buttons (T089) need US2's links provider.
- **US4 (P2)**: needs US1 (runs exist).
- **US5 (P3)**: needs US1 (library and run lifecycle) and the Foundational identity (T029).
- **US6 (P3)**: needs US1 (action service and attachment validation, T048). Independent of US2–US5.

### Within Each User Story

- Tests first, and they must fail
- Models → store → service → handlers → frontend API slice → components → routes
- Backend and frontend tasks of a story ship as separate PRs; the frontend PR uses MSW until the backend merges

### Parallel Opportunities

- Setup: T002, T004, T005 in parallel after T001
- Foundational: T010 parallel with T009; T012–T017 in parallel; T025 parallel with T023/T024; T027 and T032 in parallel with store work
- Each story's test tasks marked [P] run in parallel
- After Foundational, US1, US2 (backend links + upstream PR) and the US6 provisioning/k8s tasks (T119–T123, using only Foundational attachment code plus T048) can proceed in parallel by different developers
- Frontend tasks marked [P] touch different files and can run alongside backend tasks of the same story

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Templating unit tests in RA/templating/render_test.go"
Task: "Executor unit tests in RA/executor/http_test.go"
Task: "Dispatcher unit tests in RA/dispatcher/dispatcher_test.go"
Task: "API integration tests in pkg/tests/api/alerting/api_response_actions_test.go"

# Independent backend pieces:
Task: "Destination matching and dialer guard in RA/executor/destinations.go, RA/executor/dialer.go"
Task: "Usage statistics in RA/usagestats.go"
Task: "Nav entry in pkg/services/navtree/navtreeimpl/navtree.go"

# Frontend in parallel with backend:
Task: "RTKQ endpoints in UA/api/responseActionsApi.ts"
Task: "ActionsListPage in UA/components/response-actions/library/ActionsListPage.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Upstream grafana/alerting templates change (T058)"
Task: "Link forgery suite in RA/links/token_test.go"
Task: "Rate limiters in RA/links/ratelimit.go"
Task: "/alerting/respond route in pkg/api/api.go"
Task: "Email partial in emails/templates/partials/alerting/instance_details.mjml"
Task: "responseLink in the template editor (language.ts, alertManagerSuggestions.ts)"
```

## Parallel Example: User Story 6

```bash
Task: "File provisioning field in pkg/services/provisioning/alerting/rules_types.go"
Task: "CUE + compat for the k8s AlertRule"
Task: "Cloud-migration snapshot field"
Task: "Rule form values and conversions in UA/types/rule-form.ts etc."
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1 (backend PR, then frontend PR)
4. **STOP and VALIDATE**: quickstart.md scenarios 1 and 2, the SC-002 dedupe test, toggle-off behaviour
5. Demo behind `alertingResponseActions`

### Incremental Delivery (matches plan.md "Delivery slices")

1. Slice 0: Setup + Foundational
2. Slice 1: US1 (+ US4 backend visibility already in) → MVP
3. Slice 2: US6 rule editor and US4 run pages / Runs tab
4. Slice 3a/3b: upstream `grafana/alerting` PR, then US2
5. Slice 4: US3
6. Slice 5: US5
7. Polish

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Then:
   - Developer A: US1 backend → US3 backend
   - Developer B: upstream `grafana/alerting` PR → US2 backend
   - Developer C: US1/US4/US3 frontend
   - Developer D: US6 surfaces → US5

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Comments in code explain *why* only, with no links (AGENTS.md)
- Never log, return or store unredacted secure values; `models.NewRecordedRequest` is the only way to build a recorded request
- Get human approval before any `git push` (AGENTS.md "Human Review Gates")
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own
