# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams define reusable actions once, in an org-wide **action library**. An action is either an HTTP request (with secure headers, templated URL and body, and an allowlist of destinations) or a Grafana operation. Teams attach actions to Grafana-managed alert rules in **Automatic** or **Manual** mode. Actions run:

- automatically, exactly once per firing episode even on HA installations;
- with one click from Grafana; or
- from signed **response links** in Slack, Teams, email and webhook notifications.

An action can require an approval quorum. Every run is recorded with its request and response, with secrets redacted.

**Technical approach**:

- **Backend**: A new `pkg/services/ngalert/responseactions/` service tree, built inside `AlertNG`, with:
  - SQL tables added through ualert migrations;
  - REST handlers in `pkg/services/ngalert/api`;
  - a dispatcher fed by the state transitions that `ProcessEvalResults` already returns;
  - an HTTP executor with a dialer guard and redirect allowlist;
  - JWS-signed links using the existing `signingkeys` service;
  - a per-org *Alerting actions* service account for Grafana operations.

  Attachments are stored as a JSON column on `alert_rule` and `alert_rule_version`, and they flow through every rule surface (ruler, provisioning, export/HCL, file provisioning, k8s `AlertRule`).
- **External module**: Notification buttons and the `responseLink` template function need an additive change in the external `github.com/grafana/alerting` module.
- **Frontend**: New pages under `public/app/features/alerting/unified/` for the library, runs, run detail and the anonymous confirmation page. Also a new rule-editor step, a rule-detail **Runs** tab, a per-instance **Run action** menu and timeline entries.

All of this sits behind the `alertingResponseActions` feature toggle. See [research.md](./research.md) for the 16 decisions behind this plan.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, from `go.mod`). TypeScript and React 18 (frontend, Node v26.13.0 from `.nvmrc`).

**Primary Dependencies**:

- **Backend**:
  - ngalert (state manager, scheduler, rule store, multi-org Alertmanager, silences)
  - `github.com/grafana/alerting`: templates, notifiers, `http.TransportConfig`. Needs an upstream change (R9).
  - `pkg/services/secrets` (envelope encryption)
  - `pkg/services/signingkeys` (ES256 JWS via `go-jose/v4`)
  - `pkg/services/serviceaccounts`
  - `pkg/services/accesscontrol`
  - `golang.org/x/time/rate`, `xorm` / `sqlstore` migrator
  - `pkg/infra/usagestats`, Prometheus client
- **Frontend**:
  - `@grafana/ui`, `@grafana/runtime` (OpenFeature `useFlag*`), `@grafana/alerting`
  - RTK Query (`alertingApi`), `react-hook-form` v7
  - MSW for tests

**Storage**: Grafana's SQL database (SQLite, MySQL or Postgres) through the `sqlstore` migrator:

- Six new tables: `alert_response_action`, `alert_response_run`, `alert_response_approval`, `alert_response_acknowledgement`, `alert_response_link_use`, `alert_response_service_account`.
- One settings table: `alert_response_settings`.
- One new JSON column, `response_actions`, on `alert_rule` and `alert_rule_version`.

See [data-model.md](./data-model.md).

**Testing**:

- **Go**:
  - `go test` with testify.
  - `testing/synctest` for time-dependent logic (AGENTS.md).
  - `httptest.Server` for the executor.
  - `TestIntegration*` store and API tests across the SQL matrix.
  - RBAC role snapshots in `pkg/services/ngalert/accesscontrol/testdata`.
- **Frontend**: Jest, React Testing Library and MSW, following the `frontend-testing-strategy` skill and `unified/TESTING.md`.
- **E2E**: a Playwright spec in `e2e-playwright/alerting-suite/`.

**Target Platform**: Grafana server (Linux, macOS or Windows), OSS, Enterprise and Cloud builds, in single-instance and HA deployments (gossip or Redis peers, with or without `ha_single_node_evaluation`). The UI targets modern browsers, plus mobile browsers for the confirmation page (SC-003).

**Project Type**: Web service plus web application, inside the existing Grafana monorepo, with Go backend and React frontend.

**Performance Goals**:

- Rules without attachments pay no measurable cost on the evaluation hot path: one nil or length check per evaluation.
- The dispatcher does one batch insert per evaluation that has qualifying transitions.
- Alert storms of hundreds of instances are bounded by the per-org cap (60 per minute by default) and a worker pool of 8 per replica.
- The confirmation page is interactive in under 2 s on mobile (SC-003 is under 30 s end to end).
- Run list p95 is under 300 ms for 100k runs per org, using the `(org_id, …, created)` indexes.

**Constraints**:

- Exactly once per episode with only the shared DB, no coordination service (FR-021).
- Secrets never leave the encrypted store except into the outgoing request (FR-005, FR-044, SC-005).
- Links are tamper-proof and expiring (FR-032).
- A `GET` never mutates anything (FR-033).
- The action timeout is at most 60 s.
- Response bodies are stored only up to 4 KiB.
- Frontend and backend ship in separate PRs (AGENTS.md).
- The upstream `grafana/alerting` PR must merge and be bumped in `go.mod` before the notifier-button work.

**Scale/Scope**:

- Up to roughly 1000 actions per org.
- Up to 10 attachments per rule.
- 30-day run retention, which at the cap is ≤ 2.6M runs per org per month. Retention cleanup runs in batches.
- Six user stories and 53 FRs.
- About 8 new backend packages and about 25 new frontend components and pages.

All Technical Context unknowns were resolved in [research.md](./research.md). No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no ratified principles. These gates are therefore taken from the repository's binding guidance: `AGENTS.md`, `public/app/features/alerting/unified/AGENTS.md`, `contribute/backend/instrumentation.md` and `contribute/backend/style-guide.md`.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md) | PASS | PASS | The attachment column mirrors `notification_settings`. Migrations live in `ualert/`. Stores follow `ngalert/store`. Handlers use the ngalert Swagger tooling. The RBAC fixed roles go in `ngalert/accesscontrol/roles.go`. The cleanup job goes in `pkg/services/cleanup`. Frontend routes go in `alerting/routes.tsx`, and the anonymous route copies the public-dashboard pattern. |
| G2 | Business logic in `pkg/services/<domain>/`, thin handlers (AGENTS.md) | PASS | PASS | Logic lives in `ngalert/responseactions/service`. Handlers only parse requests, call the service and map errors. |
| G3 | Write tests; use `testing/synctest` rather than sleeps; `TestIntegration*` only when the SQL matrix is needed (AGENTS.md, style guide) | PASS | PASS | See R16. The store race and approval tests are integration tests. Executor, links and dispatcher tests are unit tests with synctest. |
| G4 | Separate frontend and backend PRs (AGENTS.md) | PASS | PASS | The delivery slices below are split into BE and FE PRs, plus the upstream `grafana/alerting` PR. |
| G5 | Security: no XSS, injection or command execution (AGENTS.md) | PASS | PASS | Plain-text rendering (FR-053). Header CRLF refusal and URL component encoding (FR-020). Destination allowlist, dialer CIDR guard and redirect checks (R6). Parameterised SQL only. No shell execution (a non-goal). Signed links (R8). Secret redaction before storage (R12). Copy as curl uses single-quote escaping. |
| G6 | Feature toggle via `featuremgmt` and generated code (AGENTS.md) | PASS | PASS | `alertingResponseActions`, `FeatureStagePublicPreview`, `Expression: "false"`, then `make gen-feature-toggles`. The frontend reads it through OpenFeature, as `unified/AGENTS.md` requires. |
| G7 | Wire DI regenerated when service init changes (AGENTS.md) | PASS | PASS | The service is built inside `AlertNG.init()`. New `ProvideService` parameters (`signingkeys.Service`, `serviceaccounts.Service`) need `make gen-go`. |
| G8 | Metrics conventions: registration, cardinality, naming (instrumentation.md) | PASS | PASS | Five metrics with `grafana_alerting_` names and low-cardinality labels (no org, rule or action IDs). They are registered once through the ngalert metrics registry (R15). |
| G9 | Comments explain *why*, with no links (AGENTS.md) | PASS | PASS | Applies at implementation. Noted for tasks. |
| G10 | Frontend data fetching from generated `@grafana/api-clients` (unified/AGENTS.md) | **DEVIATION** | **DEVIATION (justified)** | The API is REST (R2), so no generated client exists. A hand-written `responseActionsApi.ts` injects endpoints into `alertingApi`. See Complexity Tracking. |
| G11 | No new dependencies without approval (unified/AGENTS.md) | PASS | PASS | No new npm or Go modules. `go-jose/v4` and `x/time/rate` are already in `go.mod`. The `grafana/alerting` bump is a version update of an existing dependency. |
| G12 | Human review gate before `git push` (AGENTS.md) | PASS | PASS | This plan pushes nothing. Each PR is shown for approval first. |
| G13 | Service compatibility for unified storage (AGENTS.md) | N/A | N/A | Unified storage is not touched. The k8s `AlertRule` uses its existing legacy SQL storage. |

**Result**: PASS, with one justified deviation (G10). There are no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── actions-api.md
│   ├── runs-api.md
│   ├── response-links.md
│   └── rule-attachments.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# ── Backend (Go) ──────────────────────────────────────────────────────────────
pkg/services/featuremgmt/registry.go                      # + alertingResponseActions (then make gen-feature-toggles)
pkg/setting/setting_unified_alerting.go                   # + [unified_alerting.response_actions] parsing
conf/defaults.ini, conf/sample.ini                        # + section and defaults

pkg/services/accesscontrol/models.go                      # + alert.actions:{read,write,approve}, alert.actions.settings:write
pkg/services/ngalert/accesscontrol/roles.go               # + fixed:alerting.actions:{reader,writer,approver,executor}
pkg/services/ngalert/accesscontrol/testdata/*.snapshot.json

pkg/services/sqlstore/migrations/ualert/
├── response_actions_mig.go                               # new tables + indexes
└── rule_response_actions_mig.go                          # alert_rule(+_version).response_actions column
pkg/services/sqlstore/migrations/migrations.go            # register both

pkg/services/ngalert/models/alert_rule.go                 # + ResponseActions, Copy(), validation
pkg/services/ngalert/store/rules/{models,compat,alert_rule}.go   # column, conversions, EqualSpec, usage lookup
pkg/services/ngalert/schedule/registry.go                 # Fingerprint() includes ResponseActions
pkg/services/ngalert/schedule/alert_rule.go               # pass transitions to dispatcher
pkg/services/ngalert/ngalert.go                           # construct responseactions service, register API, usage stats

pkg/services/ngalert/responseactions/
├── models/            # Action, HTTPSettings, GrafanaSettings, Attachment, Run, RecordedRequest (redacting ctor), Approval, Ack
├── store/             # SQL store: actions, runs (unique insert + lookback guard), approvals, acks, link uses, settings, cleanup
├── templating/        # render URL/headers/body with grafana/alerting templates; URL component escaping; CRLF refusal
├── executor/          # HTTP executor (transport, dialer CIDR guard, redirect allowlist, retries, truncation); Grafana ops
├── identity/          # Alerting actions service account bootstrap + requester + loopback token
├── dispatcher/        # OnTransitions filter, batch insert, worker pool, rule-attachment index
├── approvals/         # decide(), quorum evaluation, pending-approval notification alert
├── links/             # JWS sign/verify, default links provider for grafana/alerting, confirm handlers, rate limiters
├── service.go         # orchestration + RBAC checks used by API handlers
└── metrics.go         # (or pkg/services/ngalert/metrics/response_actions.go)

pkg/services/ngalert/api/
├── api_response_actions.go                               # library, test, runs, approvals, acks, settings
├── api_response_links.go                                 # NoAuth inspect/confirm
├── tooling/definitions/response_actions.go               # swagger models + routes (then make swagger-gen)
├── tooling/definitions/cortex-ruler.go                   # + response_actions on Postable/GettableGrafanaRule
├── tooling/definitions/provisioning_alert_rules.go       # + responseActions on provisioned/export models
├── compat/compat.go, api_ruler.go, api_provisioning.go (HCL), validation/api_ruler_validation.go
pkg/services/provisioning/alerting/rules_types.go         # file provisioning field
pkg/services/cloudmigration/cloudmigrationimpl/snapshot_mgmt_alerts.go
pkg/api/api.go                                            # GET /alerting/respond → hs.Index with reqNoAuth
pkg/services/navtree/navtreeimpl/navtree.go               # Alerting → Response actions nav entry
pkg/services/cleanup/cleanup.go                           # run retention job
pkg/services/ngalert/notifier/alertmanager.go, templates.go     # pass links provider (live + preview)
emails/templates/partials/alerting/instance_details.mjml  # email buttons (+ rebuilt public/emails/*)

apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue # + responseActions (then make gen-apps)
pkg/registry/apps/alerting/rules/alertrule/compat.go      # k8s ↔ model conversion

pkg/tests/api/alerting/api_response_actions_test.go       # API integration tests

# ── External module (separate upstream PR, then go.mod bump) ──────────────────
github.com/grafana/alerting: templates (ResponseLinkProvider, ExtendedAlert.ResponseLinks, responseLink func),
  notify.GrafanaAlertmanagerOpts.ResponseLinks, receivers/slack/v1, receivers/teams/v1, receivers/webhook

# ── Frontend (TypeScript/React) ───────────────────────────────────────────────
public/app/types/accessControl.ts                         # + AlertingActions{Read,Write,Approve}
public/app/features/alerting/routes.tsx                   # library, runs, run detail, manual-run, /alerting/respond (anonymous, chromeless)
public/app/features/alerting/unified/
├── api/responseActionsApi.ts                             # RTKQ endpoints injected into alertingApi
├── components/response-actions/
│   ├── library/      # ActionsListPage, ActionEditorPage (HTTP + Grafana forms, inputs, secure headers, approval), TestActionDrawer
│   ├── runs/         # RunsListPage (filters), RunDetailsPage, RunStateBadge, ApprovalPanel, curl.ts (+ tests)
│   ├── respond/      # ResponseLinkConfirmPage (anonymous)
│   ├── settings/     # ResponseButtonsSetting (org admin)
│   └── RunActionMenu.tsx                                 # per-instance "Run action"
├── components/rule-editor/response-actions/ResponseActionsStep.tsx   # new step in AlertRuleForm.tsx
├── types/rule-form.ts, rule-editor/formDefaults.ts, utils/rule-form.ts  # form values ↔ DTO
├── components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts
├── components/rule-viewer/{activeTab.ts,RuleViewer.tsx}  # + Runs tab, latest-run status per action
├── components/rules/AlertInstancesTable.tsx              # + Run action column/menu
├── triage/instance-details/InstanceTimeline.tsx (+timelineUtils.ts)  # 'response-action' entries + filter
├── components/receivers/editor/{language.ts,alertManagerSuggestions.ts}  # responseLink func
└── mocks/server/handlers/responseActions.ts (+ all-handlers.ts)

e2e-playwright/alerting-suite/response-actions.spec.ts
```

**Structure Decision**: This is a web application inside the existing Grafana monorepo, so no new top-level projects are created.

- **Backend**: a new sub-tree, `pkg/services/ngalert/responseactions/`, owned by the alerting squad. Changes in other places are limited to the integration points listed above.
- **Frontend**: lives entirely under `public/app/features/alerting/unified/`, plus route, nav and access-control registrations.
- **Notification rendering**: the only cross-repository dependency is the `grafana/alerting` change.

## Delivery slices (PR sequencing)

Each slice ships its backend and frontend parts as separate PRs, and each is independently valuable behind the toggle.

| # | Slice | Stories | Backend PR | Frontend PR |
|---|---|---|---|---|
| 0 | Foundations | — | Toggle, settings, RBAC actions and roles, migrations, models and store, metrics | `AccessControlAction` entries, MSW handlers, API slice skeleton |
| 1 | Library, Test, attachments via API, automatic runs, run records | US1, US6 (API), US4 (API) | Action CRUD and Test, executor, dispatcher with dedupe, rule column through every surface, runs API, cleanup | Library pages, Test drawer, run list and detail, Copy as curl |
| 2 | Rule editor and rule detail | US6 (UI), FR-049 | Latest-runs endpoint | Response actions step, Runs tab, timeline entries |
| 3a | Upstream `grafana/alerting` | US2 | — (external PR) | — |
| 3b | Response links and buttons | US2 | Signing, inspect/confirm, acknowledgements, link silences, org setting, provider wiring, email partial | Confirmation page, org setting UI, `responseLink` in the editor |
| 4 | Manual runs and approvals | US3 | Manual run API, approvals transaction, expiry sweep, pending-approval notifications | Run action menu, approval panel |
| 5 | Grafana actions | US5 | Service account bootstrap, built-in operations, `api_request` loopback | Grafana action form |

## Observability

These are the metrics referenced in [contracts/actions-api.md](./contracts/actions-api.md). Details are in [research.md R15](./research.md#r15-observability).

- `grafana_alerting_response_action_runs_total{type,trigger,state}`
- `grafana_alerting_response_action_run_duration_seconds{type}`
- `grafana_alerting_response_action_approvals_total{decision}`
- `grafana_alerting_response_link_uses_total{operation,result}`
- `grafana_alerting_response_action_dedupe_conflicts_total`

Logging: one line per run (no secrets). Usage stats: actions per type, attachments per mode, and the share of runs from links (FR-052).

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| The upstream `grafana/alerting` PR is delayed | Slices 0–2, 4 and 5 don't depend on it. Slice 3b's backend endpoints and confirmation page can land first. Only the buttons wait. |
| Replicas compute different `FiredAt` after a missed tick | Lookback guard (R5). The docs recommend `ha_single_node_evaluation`. The SC-002 test covers skewed ticks. |
| Remote-Alertmanager mode renders no buttons | Documented preview limitation (R9). |
| The per-org cap is approximate under HA | Accepted for a safety cap (R13). The overshoot is bounded by replicas × workers. |
| Loopback `api_request` depends on Grafana's listener configuration | Validated at startup. If it is not reachable, the run fails with a clear error. Built-in operations don't use loopback. |

## Decisions recorded without stakeholder input (for review)

These are the research items marked **(review)**:

- **R2**: REST API instead of an app-platform API group.
- **R5**: Dedupe key and lookback guard. Trigger rules exclude Recovering, NoData, Error, and Paused/Updated/Deleted.
- **R6**: New `blocked_networks` setting, because no notification blocklist exists today.
- **R7**: The service account starts with basic role `None` plus an executor fixed role.
- **R8**: JWS ES256 through `signingkeys`, with link validity capped at 30 days.
- **R9**: Upstream module change, at most 5 alerts with buttons per message, no buttons in remote-Alertmanager mode.
- **Template syntax**: `responseLink` matchers use `printf` rather than nested `{{ }}`, because Go templates cannot nest actions ([contracts/response-links.md](./contracts/response-links.md#responselink-template-function)).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G10: hand-written RTK Query slice (`responseActionsApi.ts`) instead of a generated `@grafana/api-clients` client | The feature's API is REST (R2) because approvals, unique-insert runs, Test and link confirmation are transactional RPCs on ngalert's SQL store. Generated clients exist only for app-platform API groups. | A new `actions.alerting.grafana.app` group with legacy-storage adapters and custom subresources for nearly every operation would roughly double backend effort for the public preview. Planned for GA, once the semantics are stable. |
| Cross-repo change to `github.com/grafana/alerting` | The notifiers, template funcs and `ExtendedAlert` live there, and there is no extension hook (R9). | Precomputed hidden annotations cannot support the render-time `responseLink` function, and the notifiers would still need changes to render buttons. |
