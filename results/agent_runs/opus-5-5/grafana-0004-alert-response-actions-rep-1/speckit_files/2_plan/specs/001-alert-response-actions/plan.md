# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Response Actions lets an org keep a library of remediation **actions**: templated HTTP requests, or built-in Grafana operations. Actions are **attached** to Grafana-managed alert rules and run automatically on firing or resolve, or manually. Actions can be gated by a **multi-person approval** quorum. Every run gets a redacted **run record**. Notifications get signed **response links**: Acknowledge, Silence 1h/4h/24h and Run. Acknowledge and Silence work from chat without a Grafana account, after an explicit confirmation.

**Technical approach** (details in [research.md](./research.md)):

- **Engine** (R1): a new ngalert sub-package, `pkg/services/ngalert/responseactions`, consumes the `StateTransitions` that the state manager already returns to the scheduler.
- **Exactly once per episode across HA replicas** (R2, R4): a SQL unique index on `(org, rule, action, instance fingerprint, transition, FiredAt|ResolvedAt)`. Insert-or-lose decides which replica creates a run. Run state changes and approval quorum use compare-and-set updates. No new infrastructure.
- **Escaping** (R7): templates render with the notification template engine. Position-aware escaping uses sentinel substitution.
- **Outbound safety** (R8): a dial-time destination policy.
- **Storage** (R6, R5): actions, runs, approvals and acknowledgements live in new SQL tables. Attachments are a JSON column on the rule, so every rule path carries them. Secure values are encrypted with `secrets.Service` and never returned.
- **Response links** (R10–R12):
  - HMAC-signed tokens covering every parameter, with a 30-day lifetime.
  - Buttons are rendered by the `grafana/alerting` module through a new `ResponseLinkProvider` option. This is an upstream change that must land first.
  - An anonymous describe/confirm endpoint does the work. Opening a link changes nothing until the user presses Confirm.
- **Grafana actions** (R13): run under a per-org service account with basic role *None*. Built-in operations are limited in code to the triggering rule or instance. *Grafana API request* actions are restricted to org admins.
- **Frontend**: new pages and components under `public/app/features/alerting/unified/response-actions/`, a new rule-editor step, a rule-viewer tab, an instance action, an anonymous respond page and a settings switch.

Everything is gated by the `alertingResponseActions` feature toggle and the `[unified_alerting.response_actions] enabled` setting.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend. TypeScript 6 with React 19 for the frontend, on Node v26.13.0 (`.nvmrc`).

**Primary Dependencies**:
- **Backend**: ngalert (`pkg/services/ngalert`: state manager, scheduler, notifier/MultiOrgAlertmanager, AlertsRouter, accesscontrol), `github.com/grafana/alerting` (notification templates and receivers; **needs an upstream change**, R11), `secrets.Service`, `serviceaccounts.Service`, `annotations.Repository`, `accesscontrol`, `usagestats`, the `sqlstore` migrator and xorm, Prometheus `promauto`, and Wire DI.
- **Frontend**: RTK Query (`alertingApi.injectEndpoints`), `@grafana/ui`, `@grafana/alerting`, react-hook-form (rule editor), Emotion, and i18n (`t()` / `Trans`).

**Storage**: Grafana's SQL database (SQLite, MySQL, Postgres) through the `sqlstore` migrator.
- New tables: `alert_action`, `alert_action_run`, `alert_action_approval`, `alert_acknowledgement`, `alert_action_rate_window`, `alert_action_identity`.
- New columns: `alert_rule.response_actions`, `alert_rule_version.response_actions`, `ngalert_configuration.response_links_enabled`.

See [data-model.md](./data-model.md).

**Testing**:
- **Go**: `go test` unit tests, with `testing/synctest` for time; `TestIntegration*` tests across the SQL matrix for store, concurrency and HA; API integration tests in `pkg/tests/api/alerting`.
- **Frontend**: Jest, React Testing Library and MSW, following `frontend-testing-strategy` and the alerting `TESTING.md`.
- **E2E**: Playwright.

**Target Platform**: Grafana server (Linux, macOS, Windows, containers), single-instance or HA with every replica evaluating rules or with single-node evaluation. Web frontend in modern browsers. Notification targets: Slack, Microsoft Teams, email and webhook.

**Project Type**: Web application. This is a Go backend service plus a React SPA in an existing monorepo.

**Performance Goals**:
- An automatic run is sent within 30s of the firing transition at p95 (SC-001). Dispatch is asynchronous and adds no latency to rule evaluation.
- One indexed insert per (transition × automatic attachment).
- Up to the per-org cap of 60 executions/min by default.
- The worker pool is limited to 16 concurrent runs per replica.

**Constraints**:
- Exactly once per episode in HA (SC-002).
- Zero leaks of secure values (SC-006), and 100% refusal of tampered, expired or disabled links (SC-007).
- No external cache, queue or leader election (FR-015).
- Slack button URLs must be ≤ 3,000 characters.
- Response bodies are stored only up to 4 KiB.
- Action timeouts must be ≤ 60s.
- Backend and frontend ship in separate PRs (AGENTS.md).
- The feature is off by default in preview.

**Scale/Scope**:
- Orgs with thousands of rules and up to about 10 attachments per rule.
- Incident storms of hundreds of transitions per minute. The rate cap and recorded `rate_limited` runs keep these visible.
- Run history is kept for 30 days. The design target is ≤ 1M rows per org, covered by `(org_id, rule_uid, created_at)` and `(created_at)` indexes and batched retention deletes.
- About 6 new backend packages and about 15 new frontend components.

There are no remaining **NEEDS CLARIFICATION** items. All were resolved in [research.md](./research.md) (R1–R20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**, so no ratified project principles exist. The gates below therefore come from the repository's binding guidance in `AGENTS.md`, plus `public/app/features/alerting/unified/AGENTS.md` and `contribute/backend/instrumentation.md`.

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| G1 | Follow existing patterns in the surrounding code (AGENTS.md Principles) | ✅ Plan reuses existing patterns: ngalert store/migrations, swagger tooling with generated routes, `authorization.go`, fixed roles in `roles.go`, settings section parsing, `metrics.NGAlert`, cleanup jobs, RTK Query `injectEndpoints`, `RuleEditorSection` steps and settings extensions. | ✅ Contracts mirror the existing DTO styles: snake_case for the ruler API, camelCase for provisioning, `errutil` errors. |
| G2 | Write tests for new functionality; Go uses `testing/synctest`, not sleeps; frontend uses `frontend-testing-strategy` (AGENTS.md) | ✅ Test strategy is defined per layer. | ✅ [quickstart.md](./quickstart.md) lists suites per area, including SQL-matrix integration tests and HA tests. |
| G3 | Keep changes focused; avoid over-engineering (AGENTS.md) | ✅ No new services or infrastructure. The app-platform kind is deferred (R6). The approval notification reuses routing (R16). | ✅ Same. See Complexity Tracking for the upstream module change. |
| G4 | Separate PRs for frontend and backend (AGENTS.md) | ✅ Delivery split in R20. | ✅ |
| G5 | Security: prevent XSS, SQL injection and command injection (AGENTS.md) | ✅ Parameterised xorm queries only. Templates render to HTTP only, never to a shell. The respond page renders values as text (React escaping), with no `dangerouslySetInnerHTML`. | ✅ Extra controls: position-aware escaping (R7), SSRF policy (R8), signed links (R10), redaction (R5/FR-006), rate limiting (R12), least-privilege identity (R13). |
| G6 | Feature toggles defined in `featuremgmt` with code generation (AGENTS.md Key Notes) | ✅ `alertingResponseActions` plus `make gen-feature-toggles`. | ✅ |
| G7 | DB migrations in `pkg/services/sqlstore/migrations/`, tested on Postgres and MySQL (AGENTS.md) | ✅ `ualert/response_actions_mig.go`, appended to `migrations.go`. | ✅ Unique and conditional-update semantics are checked on all three dialects (quickstart). |
| G8 | Wire DI regenerated after service init changes (AGENTS.md) | ✅ The service is constructed inside `ngalert.ProvideService`/`init()`. New Wire providers (`ProvideStore`) need `make gen-go`. | ✅ |
| G9 | Metrics follow `contribute/backend/instrumentation.md` (AGENTS.md Code Review Rules) | ✅ Registered once through `metrics.NGAlert`; bounded label sets; `grafana_alerting_` prefix. | ✅ [contracts/configuration-rbac-observability.md](./contracts/configuration-rbac-observability.md) §4. |
| G10 | Backend test classification: `TestIntegration*` only for SQL-matrix tests (AGENTS.md) | ✅ | ✅ Store, concurrency and HA tests are `TestIntegration*`. Renderer, signer and policy tests are plain unit tests. |
| G11 | Comments explain *why*; no links in code comments (AGENTS.md) | ✅ Applies during implementation. | ✅ |
| G12 | Human review gate before `git push` (AGENTS.md) | ✅ This step does not push. | ✅ |
| G13 | Alerting frontend: use RTK Query, prefer `@grafana/alerting` and `@grafana/ui` layout components, MSW tests with RBAC enabled (alerting AGENTS.md) | ✅ | ✅ R19. The `@grafana/api-clients` preference does not apply because these are legacy ngalert endpoints without a generated client. Recorded in R6. |

**Result**: all gates pass, with nothing unjustified. One item is listed under Complexity Tracking for visibility.

**Spec departures carried into the design**: the spec's security departures from the PRD are implemented as specified. They are the manual-run permission, redaction, the identity scope, link signing and lifetime, outbound safety and atomic exactly-once behaviour. The items marked **(confirm)** in research.md (R6, R13) should be reviewed by the Alerting squad and Access Control reviewers, but they do not block planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── response-links.md
│   ├── rule-attachments.md
│   └── configuration-rbac-observability.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# --- Upstream dependency (separate repository, lands first) ---
github.com/grafana/alerting
├── notify/ (GrafanaAlertmanagerOpts.ResponseLinkProvider)
├── templates/ (ExtendedAlert.ResponseLinks, responseLink func)
└── receivers/{slack,teams,email,webhook}/ (buttons, responseLinks payload)

# --- Backend ---
pkg/services/featuremgmt/registry.go                       # alertingResponseActions toggle (+ generated files)
pkg/setting/setting_unified_alerting.go                    # [unified_alerting.response_actions]
conf/defaults.ini, conf/sample.ini

pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # new tables + columns
pkg/services/sqlstore/migrations/migrations.go                    # register (append)

pkg/services/accesscontrol/models.go                       # alert.actions:{read,write,approve}
pkg/services/ngalert/accesscontrol/roles.go                # fixed:alerting.actions:{reader,writer,approver}
pkg/services/ngalert/accesscontrol/response_actions.go     # run/ack/approve authorization helpers

pkg/services/ngalert/models/response_actions.go            # Action, Attachment, Run, Approval, Ack, validation
pkg/services/ngalert/models/alert_rule.go                  # AlertRule.ResponseActions (+ diff/validate)
pkg/services/ngalert/store/rules/{models.go,compat.go}     # response_actions column mapping
pkg/services/ngalert/store/responseactions/                # action/run/approval/ack/rate/identity stores
pkg/services/ngalert/store/admin_configuration.go          # response_links_enabled

pkg/services/ngalert/responseactions/
├── service.go          # library CRUD, test, manual runs, approvals, cancellation
├── dispatcher.go       # StateTransitions → automatic runs (insert-or-lose)
├── executor.go         # worker pool, retries, rate cap, recording, metrics/logs
├── render/             # template rendering + sentinel escaping + redaction
├── httpexec/           # outbound client: destination policy, redirects, limits
├── grafanaops/         # create_silence, add_annotation, pause_rule, api_request
├── identity/           # per-org alerting actions service account + token
├── approvalnotify/     # synthetic approval-request alerts via AlertsRouter
├── links/              # token signer/verifier, ResponseLinkProvider, rule attachment cache
├── respond/            # anonymous describe/confirm handlers + rate limiter
├── sweeper.go          # expiry, interrupted runs, rate-window cleanup
└── usagestats.go
pkg/services/ngalert/metrics/response_actions.go
pkg/services/ngalert/schedule/alert_rule.go                # pass transitions to dispatcher
pkg/services/ngalert/ngalert.go                            # construct service, register API, Run sweeper
pkg/services/ngalert/notifier/alertmanager.go              # pass ResponseLinkProvider to module
pkg/services/ngalert/notifier/templates.go                 # preview provider for template test

pkg/services/ngalert/api/tooling/definitions/response_actions.go   # swagger models/routes
pkg/services/ngalert/api/generated_base_api_response_actions.go    # generated
pkg/services/ngalert/api/api_response_actions.go                   # handlers
pkg/services/ngalert/api/authorization.go                          # route permissions
pkg/services/ngalert/api/tooling/definitions/{cortex-ruler.go,provisioning_alert_rules.go,admin.go}
pkg/services/ngalert/api/{api_ruler.go,validation/api_ruler_validation.go,compat/compat.go,hcl/}
pkg/services/provisioning/alerting/rules_types.go
apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue  # + make gen-apps
pkg/registry/apps/alerting/rules/alertrule/compat.go
pkg/api/api.go                                              # anonymous /alerting/respond + /api/alerting/respond
pkg/services/navtree/navtreeimpl/navtree.go                 # Actions / Runs nav entries
pkg/services/cleanup/cleanup.go                             # retention job

# --- Backend tests ---
pkg/services/ngalert/responseactions/**/*_test.go
pkg/services/ngalert/store/responseactions/*_test.go        # TestIntegration* (SQL matrix)
pkg/tests/api/alerting/api_response_actions_test.go         # API + RBAC + respond endpoint
pkg/services/ngalert/responseactions/ha_test.go             # multi-scheduler exactly-once

# --- Frontend ---
public/app/features/alerting/routes.tsx                     # routes (+ anonymous /alerting/respond)
public/app/features/alerting/unified/featureToggles.ts      # responseActionsEnabled()
public/app/features/alerting/unified/response-actions/
├── api/responseActionsApi.ts            # alertingApi.injectEndpoints
├── library/ActionsListPage.tsx, ActionEditorPage.tsx, ActionForm/*, ActionTestDrawer.tsx
├── runs/RunsPage.tsx, RunDetailsPage.tsx, RunsTable.tsx, RunRequestView.tsx, copyAsCurl.ts
├── runs/RunConfirmPage.tsx              # manual run confirmation (login required)
├── approvals/ApprovalPanel.tsx
├── respond/RespondPage.tsx              # anonymous, chromeless
└── settings/ResponseLinksSetting.tsx    # registered via settings/extensions.ts
public/app/features/alerting/unified/components/rule-editor/ResponseActionsStep.tsx
public/app/features/alerting/unified/components/rule-editor/alert-rule-form/{AlertRuleForm.tsx,formValuesToAppPlatform.ts}
public/app/features/alerting/unified/{types/rule-form.ts,rule-editor/formDefaults.ts,utils/rule-form.ts}
public/app/features/alerting/unified/components/rule-viewer/{activeTab.ts,RuleViewer.tsx,tabs/Runs.tsx}
public/app/features/alerting/unified/components/rules/{AlertInstancesTable.tsx,AlertInstanceRunAction.tsx}
public/app/features/alerting/unified/triage/instance-details/InstanceDetailsDrawer.tsx
public/app/features/alerting/unified/hooks/useAbilities.ts
public/app/types/{accessControl.ts,unified-alerting-dto.ts}
public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts
public/locales/en-US/grafana.json                           # make i18n-extract
e2e-playwright/alerting-suite/response-actions.spec.ts

# --- Docs (tracked outside this spec; listed for completeness) ---
docs/sources/alerting/configure-notifications/response-actions/
```

**Structure Decision**: The feature lives in Grafana's existing web-application layout and adds no new projects or modules:

- The backend is a new ngalert sub-package, `pkg/services/ngalert/responseactions`, plus a store package, `pkg/services/ngalert/store/responseactions`, wired through the existing `ngalert.AlertNG` service. Rule-path changes are made in place in the existing conversion and validation files.
- The frontend is a new feature folder inside `public/app/features/alerting/unified/`, plus targeted edits to the rule editor, rule viewer, instances table and routes.
- The only work outside this repository is the `grafana/alerting` module change (R11).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. One item is listed for visibility:

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Cross-repository change in `github.com/grafana/alerting` (provider option, template data, `responseLink` function, channel buttons) | Notification payloads and template functions are built only inside that module. Grafana has no hook for per-alert buttons or custom template functions (R11). | A reserved `__responseLinks__` annotation set in `StateToPostableAlert` cannot support `responseLink` with custom parameters, fixes the link issue time when state is computed, and still needs module changes to render buttons. |
| Synthetic approval-request alert through the existing router (R16) | FR-026 requires approval requests to use the rule's notification channels without new configuration. | Calling contact points directly would duplicate Alertmanager routing, grouping and inhibition, and bypass notification history. |
