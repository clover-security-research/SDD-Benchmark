# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Response Actions adds an org-wide library of reusable actions (HTTP request, Grafana operation) that can be attached to Grafana-managed alert rules and run automatically once per firing episode or on demand, with optional multi-person approval, a masked run history, and tamper-evident response links (Acknowledge, Silence, Run) in notifications.

Technical approach, in one paragraph: a new backend package `pkg/services/ngalert/actions/` owns the library, the run engine, approvals, response links and the service identity. It stores its data in new SQL tables created by the existing `ualert` migrations and relies on unique indexes and conditional updates in the shared database for every "exactly once" guarantee (episode latch, approval quorum, rate limit), so no coordination beyond the database is needed. Automatic runs hook into the state transitions already returned by `state.Manager.ProcessEvalResults` in the scheduler. Outbound requests go through a dedicated guarded HTTP client that checks the address actually connected to and controls redirects itself. Attachments become a `responseActions` field of the rule model, carried through the ruler API, the provisioning API, file provisioning, export and the app-platform rule kind. Response links are compact ES256 JWS tokens signed with the existing `signingkeys` service; the no-login confirmation page is server-rendered. The frontend adds library, runs and rule-editor surfaces under `public/app/features/alerting/unified/` using RTK Query. Rendering buttons inside Slack, Teams and webhook messages and the `responseLink` template function live in the external `github.com/grafana/alerting` module, which needs a companion change (see [research.md](./research.md) R10).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript 6 with React 19.2 (frontend, `package.json`); Node 26.13 (`.nvmrc`)

**Primary Dependencies**: Backend: `pkg/services/ngalert` (state manager, scheduler, notifier, rule store, access control), `github.com/grafana/alerting` (notifiers and notification templates, external module), `pkg/services/secrets`, `pkg/services/signingkeys` with `go-jose/v4`, `pkg/services/serviceaccounts`, `pkg/services/accesscontrol`, `pkg/services/featuremgmt`, `pkg/infra/kvstore`, xorm via `sqlstore`, Prometheus client. Frontend: `@grafana/ui`, `@grafana/data`, `@grafana/runtime`, `@grafana/alerting`, Redux Toolkit / RTK Query, `react-hook-form`, Emotion

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL) through `sqlstore`; new tables added in `pkg/services/sqlstore/migrations/ualert/`; one new column on `alert_rule` and `alert_rule_version`; per-org switches in `kvstore`. No new infrastructure

**Testing**: Go `testing` with `testify`, `testing/synctest` for time-dependent logic, `TestIntegration*` tests for the SQL matrix, API tests in `pkg/tests/api/alerting/`; frontend Jest + React Testing Library + MSW per `public/app/features/alerting/unified/TESTING.md`; Playwright for one end-to-end path

**Target Platform**: Grafana server on Linux, single node and highly available (several replicas sharing one database, every replica evaluating or only one); browsers supported by Grafana

**Project Type**: Web application inside the Grafana monorepo (Go backend service + React frontend feature area)

**Performance Goals**: Rule evaluation and notification delivery degrade by no more than 5% at the per-org execution cap (SC-012); run record visible within 5 s of a run finishing (SC-005); no-login silence confirmed in two interactions and under 30 s (SC-003); zero duplicate and zero missed automatic runs over 10,000 episodes on 3 replicas (SC-002)

**Constraints**: Exactly-once and at-most-once guarantees must hold with only the shared database (FR-018, FR-026, FR-056); secure values never leave the server or reach storage unencrypted or unmasked (FR-005, FR-046); nothing is written on the rule-evaluation path unless an instance of a rule with attachments changes into or out of firing; response body capture bounded to 4 KiB and all reads bounded by the action timeout (max 60 s); frontend and backend delivered as separate pull requests (`AGENTS.md`)

**Scale/Scope**: Default cap of 60 executions per org per minute; run history kept 30 days (worst case about 2.6 million rows per org at the cap, purged in batches); 7 new tables, about 20 HTTP endpoints, 1 server-rendered public page, about 8 frontend screens or panels, 3 fixed roles plus one internal role, 1 feature toggle, 1 settings section, 1 upstream module change

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. This was already recorded in the specification. In its place the plan is checked against the repository's binding guidance in `AGENTS.md` and the directory-scoped agent files.

| Gate (source) | Status | How the plan complies |
|---|---|---|
| Follow existing patterns in surrounding code (`AGENTS.md` Principles) | PASS | New code sits inside `pkg/services/ngalert/` and `public/app/features/alerting/unified/`; reuses the generated-API tooling, `ualert` migrations, `accesscontrol` roles, `notifier` crypto and silence service, RTK Query `alertingApi` |
| Tests for new functionality; `testing/synctest` over sleeps; frontend testing skill | PASS | Test approach per layer is in Technical Context and [quickstart.md](./quickstart.md); retry, expiry, retention and rate-window logic are tested with `synctest` |
| Keep changes focused, avoid over-engineering | PASS | One backend package, SQL only, no queue or lock service; deferred items are listed in research rather than built |
| Separate PRs for frontend and backend | PASS | Delivery slices below split backend and frontend; every backend slice is inert behind the toggle |
| Security: prevent XSS, SQL injection, command injection | PASS | Server-rendered page uses `html/template` and a strict CSP; all SQL is parameterised through xorm; no shell execution; request templating is structural (research R6) |
| Metrics follow `contribute/backend/instrumentation.md` | PASS | Four metrics with bounded labels and no org label (research R19); naming and registration to be verified against that document during implementation |
| Wire, feature toggles, CUE, swagger regenerated by the documented commands | PASS | `make gen-go`, `make gen-feature-toggles`, `make gen-cue`, `make gen-apps`, `make swagger-gen`, `make i18n-extract` are listed as steps of the slices that need them |
| Database migrations live in `pkg/services/sqlstore/migrations/` and are tested on the SQL matrix | PASS | New file in `ualert/`, registered in `migrations.go`; store tests are `TestIntegration*` |
| Comments explain why only; no links in code comments | PASS | Implementation rule, repeated in quickstart |
| No `git push` without human approval | PASS | Planning step only; nothing is pushed |

**Result**: no violations. Complexity Tracking is empty.

**Post-design re-check (after Phase 1)**: still PASS. The design added one item worth naming: the work in the external `github.com/grafana/alerting` module (research R10). It does not violate a gate, but it is a cross-repository dependency that the tasks step must schedule first for stories 3 and 7.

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
│   ├── action-templating.md
│   └── configuration-and-permissions.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── actions/                              # NEW: the feature's backend package
│   ├── models.go                         # Action, Input, Attachment, Run, Approval, Ack, errors
│   ├── service.go                        # Library CRUD, attachment validation, test, manual run
│   ├── dispatcher.go                     # State transitions -> episode latch -> runs
│   ├── executor.go                       # Worker pool, retries, recording, masking
│   ├── approvals.go                      # Decisions, quorum, expiry, cancel-on-edit
│   ├── ratelimit.go                      # Per-org fixed-window counter in SQL
│   ├── sweeper.go                        # Retention, expiry, stuck runs, stale latches
│   ├── render/                           # Request templating with positional escaping
│   ├── httpguard/                        # Guarded HTTP client: destination and redirect rules
│   ├── grafanaops/                       # Built-in Grafana operations and API-request operation
│   ├── identity/                         # Per-org service identity
│   ├── links/                            # Token signing, verification, confirm page (html/template)
│   ├── store/                            # xorm stores for the new tables
│   └── metrics.go
├── models/alert_rule.go                  # + ResponseActions on AlertRule, diff and validation
├── store/rules/                          # + response_actions column mapping
├── schedule/alert_rule.go                # + pass transitions from ProcessEvalResults to dispatcher
├── api/
│   ├── tooling/definitions/response_actions.go   # NEW: swagger route and model definitions
│   ├── generated_base_api_response_actions.go    # NEW: generated
│   ├── api_response_actions.go                   # NEW: handlers
│   ├── api_response_links.go                     # NEW: no-login page handlers
│   ├── authorization.go                          # + evaluators for the new routes
│   ├── tooling/definitions/cortex-ruler.go       # + response_actions on rule DTOs
│   ├── tooling/definitions/provisioning_alert_rules.go
│   └── hcl/, api_ruler_export.go, compat/        # + export of attachments
├── accesscontrol/roles.go                # + fixed:alerting.actions:* roles
├── notifier/                             # + link provider passed to the Alertmanager, approval notices
├── metrics/                              # + registration of action metrics
└── ngalert.go                            # + wiring, sweeper start, usage stats

pkg/services/accesscontrol/models.go      # + alert.actions:* action constants
pkg/services/featuremgmt/registry.go      # + alertingResponseActions toggle (then generated files)
pkg/setting/setting_unified_alerting.go   # + UnifiedAlertingResponseActionsSettings
conf/defaults.ini, conf/sample.ini        # + [unified_alerting.response_actions]
pkg/services/sqlstore/migrations/
├── ualert/response_actions_mig.go        # NEW: tables and rule column
└── migrations.go                         # + registration
pkg/services/provisioning/alerting/rules_types.go   # + responseActions in rule files
pkg/services/navtree/navtreeimpl/         # + nav entries behind toggle and permission
pkg/api/api.go                            # + index route for new SPA paths
apps/alerting/rules/kinds/alertRule.cue   # + responseActions on the rule kind (then generated)
emails/templates/ng_alert_notification.mjml, .txt   # + response buttons
pkg/tests/api/alerting/api_response_actions_test.go # NEW: API and permission matrix tests

public/app/features/alerting/unified/
├── api/responseActionsApi.ts             # NEW: RTK Query endpoints on alertingApi
├── components/response-actions/          # NEW
│   ├── library/                          # List, form (HTTP and Grafana types), test drawer, lint warning
│   ├── runs/                             # Runs table, run detail, copy as curl, approval panel
│   ├── rule-editor/ResponseActionsStep.tsx
│   ├── instance/RunActionMenu.tsx
│   └── settings/ResponseButtonsSetting.tsx
├── components/rule-editor/alert-rule-form/   # + mount the Response actions step
├── components/rule-viewer/tabs/Runs.tsx      # NEW: Runs tab
├── components/rules/ state history views     # + runs and acknowledgements on the instance timeline
├── utils/response-actions.ts, curl.ts        # NEW
└── mocks/server/handlers/responseActions.ts  # NEW: MSW handlers
public/app/features/alerting/routes.tsx       # + /alerting/response-actions routes
public/app/types/unified-alerting-dto.ts      # + response_actions on rule DTOs
public/locales/en-US/grafana.json             # via make i18n-extract

docs/sources/alerting/
├── configure-notifications/response-actions/ # NEW: user docs, security model, recipes
└── set-up/                                   # + configuration and RBAC reference updates
```

**Structure Decision**: The feature is built as part of Grafana Alerting in the existing monorepo layout: one new Go package, `pkg/services/ngalert/actions/`, with small focused sub-packages, wired from `pkg/services/ngalert/ngalert.go`; HTTP handlers follow the ngalert generated-API pattern in `pkg/services/ngalert/api/`; frontend code lives under `public/app/features/alerting/unified/` next to the rule editor and rule viewer it extends. No new Go module, app or plugin is introduced. Button rendering for Slack, Teams and webhook payloads and the `responseLink` template function are implemented in `github.com/grafana/alerting` and consumed through a dependency bump.

### Delivery slices

Backend and frontend are separate pull requests. Every slice is inert while the toggle is off.

| # | Slice | Stories | Side |
|---|---|---|---|
| 1 | Toggle, settings, permissions and roles, migrations, models and stores | all | backend |
| 2 | Library API, secure headers, request rendering, guarded HTTP client, executor, rate limit, Test | 1, 8 | backend |
| 3 | `responseActions` on rules (ruler, provisioning, files, export, rule kind), dispatcher and episode latch, sweeper, metrics | 1, 8 | backend |
| 4 | Runs API with visibility rules | 2 | backend |
| 5 | Library UI, rule-editor step, runs UI, timeline entries | 1, 2 | frontend |
| 6 | Manual runs and approvals API, approval notices | 4, 5 | backend |
| 7 | Run action menu, confirm page, approval UI | 4, 5 | frontend |
| 8 | Upstream `grafana/alerting` change: link provider hook, `responseLink`, buttons, webhook field | 3, 7 | external |
| 9 | Link signing and verification, no-login page, acknowledgements, org switch, email template, dependency bump | 3, 7 | backend |
| 10 | Settings switch UI, acknowledgement display, template preview | 3, 7, 8 | frontend |
| 11 | Service identity and Grafana operations | 6 | backend |
| 12 | Grafana action form | 6 | frontend |
| 13 | Documentation, usage stats, end-to-end and HA verification | 8 | both |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
